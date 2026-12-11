// Original-client route bridge (docs/original-client-play.md, 2026-12-06).
// Runs the existing authoritative field rules headless: FieldWorlds (Reimagined.Server) over CombatWorld (Reimagined.Combat) and
// RunService (Reimagined.Runs), exactly as the in-process FieldChecks compose them. The Python protocol front
// (work/original-client-run/zone_c.py --bridge) connects to 127.0.0.1:<port> and exchanges newline-delimited JSON:
//   front -> rules: hello, pos, command{name}, request{seq,actionId,target}, zonejump{exitId}, bye
//   rules -> front: entered, zone, spawn, despawn, move, hp, cast, cancel, effect, death, combat, party, result, log
// The rules own monsters, companions, auto-casting, damage, HP and death; the front only translates. Loopback only.
using System.Net;
using System.Net.Sockets;
using System.Numerics;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using Reimagined.Combat;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public static class Program
{
    public static int Main(string[] argv)
    {
        var a = Args.Parse(argv);
        if (a.SelfTest) return SelfTest.Run(a);
        using var bridge = new Bridge(a);
        bridge.Load();
        Console.WriteLine($"READY port={a.Port}");
        bridge.Serve();
        return 0;
    }
}

public sealed record Args(string ProjectRoot, string StateDir, int Port, int Territory, bool AutoEngage, double Seconds, bool SelfTest,
    string CharacterName, bool StartNearMonster, bool SpawnDataset = true, long StartNearInstance = 0, int TestCareerLevel = 0,
    bool ClientTimed = true, bool AutoAttacks = true, bool LevelHp = true, bool Roam = false, bool NativeMove = true)
{
    public static Args Parse(string[] argv)
    {
        string Get(string key, string fallback)
        {
            var i = Array.IndexOf(argv, key);
            return i >= 0 && i + 1 < argv.Length ? argv[i + 1] : fallback;
        }
        var root = Path.GetFullPath(Get("--project-root", Directory.GetCurrentDirectory()));
        var port = int.Parse(Get("--port", "54996"));
        if (port is 17431 or 54994 or 54995) throw new ArgumentException("port reserved");
        return new Args(root, Path.GetFullPath(Get("--state", Path.Combine(root, "state/original-client"))), port,
            int.Parse(Get("--territory", "140")), !argv.Contains("--no-auto-engage"), double.Parse(Get("--seconds", "0")),
            argv.Contains("--self-test"), Get("--name", "Local Tester"), argv.Contains("--start-near-monster") || argv.Contains("--self-test"),
            !argv.Contains("--conversion-spawns"), long.Parse(Get("--start-near-instance", "0")), int.Parse(Get("--test-career-level", "0")),
            // E8: client-timed player casts (item 1), ally auto-attacks (item 3), level-scaled HP (item 2); each can be turned off
            !argv.Contains("--server-timed"), !argv.Contains("--no-auto-attacks"), !argv.Contains("--flat-hp"),
            // E10 item 2: opt-in automatic roaming to the next pack (Play-Original.ps1 -Roam)
            argv.Contains("--roam"),
            // E10 stutter fix: the client walks the player itself (launch_mem E10_AUTOMOVE, ACS 0x751); --warp-move keeps the snaps
            !argv.Contains("--warp-move") && !argv.Contains("--self-test"));
    }
}

/// <summary>One bridge = one character, one front connection at a time.</summary>
public sealed class Bridge : IDisposable
{
    public const string Owner = "original-client";
    private readonly Args a;
    private readonly JsonSerializerOptions json = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase, PropertyNameCaseInsensitive = true };
    private SkillCatalog catalog = null!;
    private TerritoryCatalog territories = null!;
    private RunService runs = null!;
    private FieldWorlds fields = null!;
    private EncounterSettings encounters = null!;
    public string CharacterId { get; private set; } = "";
    private long tick = 1;
    private readonly object gate = new();
    private readonly List<string> outbox = [];
    private readonly Dictionary<int, string> abilityByAction = [];
    // presentation state for diffs
    private readonly Dictionary<string, Shown> shown = new(StringComparer.Ordinal);
    private long eventCursor;
    private int territory;
    private Vector3 townFeet; private double townFacing; private bool townArmed = true;
    private bool inCombat;
    private long nextEngageTick;
    private int op;
    private string partyKey = "";
    public bool Auto { get; private set; } = true;
    private bool wantAllies;
    /// <summary>E5: the front reported the client finished loading (`ready`); auto-engage waits for it (re-armed on zone change).</summary>
    private bool clientReady;
    private int shownLevel = 1; private long shownExp;
    private bool playerDown;
    public List<string> Log { get; } = [];

    private sealed class Shown
    {
        public required string Kind; public double X, Y, Z, Facing; public int Hp, HpMax, Mp, MpMax; public int Generation; public bool Dead;
        public long DeadAt, MoveAt;
    }

    public Bridge(Args args) { a = args; }

    public void Load()
    {
        json.Converters.Add(new JsonStringEnumConverter(JsonNamingPolicy.CamelCase));
        var project = a.ProjectRoot;
        catalog = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        T Read<T>(string relative) => JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(project, relative)), json)!;
        var routes = new[] { "config/dungeons/totorak-study.json", "config/dungeons/windcut-quarry.json", "config/dungeons/eight-party-drill.json" }
            .Select(Read<EncounterSet>).ToArray();
        encounters = new EncounterSettings(routes, Read<EncounterSet[]>("config/job-trials.json"), Read<EncounterSet[]>("config/story/battle-routes.json"),
            Read<EncounterSet[]>("config/travel/field-hunts.json"), catalog.NativeItems.Where(item => item.Slot != null).Select(item => item.AsEquipment()));
        var travel = new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"), Read<RideBook>("config/travel/mounts.json"),
            Path.Combine(project, "state/conversion-cache/field-hunts"), encounters.FieldRoutes, FieldFlight.Load(Path.Combine(project, "config/travel/flight.json")));
        territories = TerritoryCatalog.Load(project);
        Directory.CreateDirectory(a.StateDir);
        // The original-client route keeps its own save (never state/server-v31/careers.json).
        runs = new RunService(catalog, Path.Combine(a.StateDir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred);
        // E5: the labelled original-client spawn dataset (docs/original-client-spawns.md) for 140/141/145; other territories and the
        // old Godot-facing servers keep the conversion-cache spawns.json. --conversion-spawns restores the old source here too.
        Func<int, string?>? dataset = a.SpawnDataset
            ? id => File.Exists(Path.Combine(project, "data/original-client/spawns", $"{id}.json")) ? Path.Combine(project, "data/original-client/spawns", $"{id}.json") : null   // E8: every dataset territory (16 ARR field maps)
            : null;
        fields = new FieldWorlds(territories, runs, catalog, travel, encounters.Equipment, encounters.FieldRoutes, dataset)
        {
            ClientLoadingHold = false,
            // implementation_choice (E6, owner direction 2026-12-06: recruited allies must visibly help): field-companion-hold-v1
            // opens at the player's cast START on this route (FieldWorlds.CompanionOpenOnPlayerCast). With the landing rule the first
            // Blizzard killed level 1-10 monsters before any ally acted (self-test: MRD 0 actions); with no hold at all the allies
            // killed everything before the player's cast landed (player 0 hits, no element state).
            CompanionOpenOnPlayerCast = true,
            CompanionFormation = true,          // FieldWorlds.CompanionFormationRule (E6 implementation_choice)
            EngageSameGround = true,            // E7: notice/auto-engage only within 6 m height and line of sight (run e6b stall)
            AutoAttacks = a.AutoAttacks,        // E8 item 3: CombatWorld.AutoAttacks (physical allies swing; implementation_choice)
            LevelHealth = a.LevelHp ? LoadLevelHealth(project) : null,  // E8 item 2: data/original-client/level-health.json
            // E8 item 7: the self-test replays one fixed session seed (default "e8seed1", override OF_FIELD_NONCE); never outside
            // of-selftest state dirs, where every session keeps its own Guid nonce
            NonceSource = Path.GetFileName(a.StateDir).StartsWith("of-selftest-", StringComparison.Ordinal)
                ? () => Environment.GetEnvironmentVariable("OF_FIELD_NONCE") is { Length: > 0 } n ? n : SelfTestNonce
                // E10 (fixed scenario): a live run may name its seed too (OF_FIELD_NONCE), so runs are comparable; logged at start
                : Environment.GetEnvironmentVariable("OF_FIELD_NONCE") is { Length: > 0 } live ? () => live : null
        };
        LoadSheetActions(project);
        Console.WriteLine($"FIELD NONCE {(Environment.GetEnvironmentVariable("OF_FIELD_NONCE") is { Length: > 0 } fn ? fn : "random (one Guid per session)")}; roam {(a.Roam ? "on (--roam)" : "off")}");
        foreach (var ability in catalog.Abilities)
            foreach (var source in ability.SourceActionIds) abilityByAction.TryAdd(source, ability.Id);
        var existing = runs.ListCharacters(Owner).FirstOrDefault();
        CharacterId = existing?.CharacterId ?? "local-tester";
        if (existing is null) runs.CreateCharacter(Op("create"), "THM", a.CharacterName);
        if (existing is null && encounters.Equipment.TryGetValue("starter.thm.staff", out var staff))
        {
            runs.GrantEquipment(Op("starter-staff"), "starter.thm.staff");
            runs.Equip(Op("starter-staff-equip"), staff);
        }
        if (runs.GetCharacter(Owner, CharacterId).Run is null) GrantTestLevel();      // in a field run: EnterTerritory does it
        var profile = runs.GetCharacter(Owner, CharacterId);
        if (profile.Run is { } run && run.Mode != RunMode.Field) throw new InvalidOperationException("character is in a non-field run: " + run.Id);
        EnterTerritory(a.Territory);
        if (a.StartNearInstance != 0) MoveNearInstance(a.StartNearInstance);
        else if (a.StartNearMonster) MoveNearMonster();
        RememberStart();
        var prog = Career().Progress.TryGetValue(Career().SelectedJobId, out var jp0) ? jp0 : null;
        shownLevel = prog?.Level ?? 1; shownExp = prog?.Experience ?? 0;
        Console.WriteLine($"SPAWNS {territory}: " + (fields.Territories.TryGetValue(territory, out var ft)
            ? $"{ft.Spawns.Count} placements, source {(ft.Spawns.FirstOrDefault()?.StatSource ?? "none")}; issues {ft.Issues.Count}: {string.Join(" / ", ft.Issues.Take(3))}" : "not a field"));
    }

    // ------------------------------------------------------------------ E8 item 2: level-scaled max HP (implementation_choice)
    public static Func<string, int, int>? LoadLevelHealth(string project)
    {
        var path = Path.Combine(project, "data/original-client/level-health.json");
        if (!File.Exists(path)) { Console.WriteLine("LEVEL HP: level-health.json missing; rules default 1000 + gear"); return null; }
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var table = doc.RootElement.GetProperty("maxHp").EnumerateObject()
            .ToDictionary(p => p.Name, p => p.Value.EnumerateArray().Select(v => v.GetInt32()).ToArray(), StringComparer.OrdinalIgnoreCase);
        Console.WriteLine($"LEVEL HP: {doc.RootElement.GetProperty("rule").GetString()} ({doc.RootElement.GetProperty("tier").GetString()}) for {table.Count} jobs; THM Lv24 {table["THM"][23]}, Lv35 {table["THM"][34]}");
        return (job, level) => table.TryGetValue(job, out var row) ? row[Math.Clamp(level, 1, row.Length) - 1] : 1000;
    }

    // ------------------------------------------------------------------ E5 (2026-12-06): sheet cast times, start point, levels
    /// <summary>Client Action sheet values (data/original-client/thm-progression.json, generated from the installed TC Action
    /// sheet: Cast100ms @0x14, Recast100ms @0x16). The rules' own ability data must agree on the base values; project
    /// modifiers (V3.1 run passives such as the level-one Quick Incantation 0.85) stay rules-only and reach the client through
    /// the ActorCast echo.</summary>
    private readonly Dictionary<int, (double Cast, double Recast, int Level)> sheetActions = [];
    public List<string> SheetMismatches { get; } = [];

    private void LoadSheetActions(string project)
    {
        var path = Path.Combine(project, "data/original-client/thm-progression.json");
        if (!File.Exists(path)) { Say("thm-progression.json missing: no sheet cast check"); return; }
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        foreach (var row in doc.RootElement.GetProperty("actions").EnumerateArray())
            sheetActions[row.GetProperty("actionId").GetInt32()] = (row.GetProperty("cast100ms").GetInt32() / 10.0,
                row.GetProperty("recast100ms").GetInt32() / 10.0, row.GetProperty("level").GetInt32());
        foreach (var ability in catalog.Abilities)
            foreach (var source in ability.SourceActionIds)
            {
                if (!sheetActions.TryGetValue(source, out var sheet) || ability.Gameplay.ValueKind != JsonValueKind.Object) continue;
                if (ability.Gameplay.TryGetProperty("castSeconds", out var cs) && cs.TryGetDouble(out var cast) && Math.Abs(cast - sheet.Cast) > 0.01)
                    SheetMismatches.Add($"{ability.Id} (Action {source}): rules castSeconds {cast} vs sheet {sheet.Cast}");
                if (ability.Gameplay.TryGetProperty("gcdSeconds", out var gs) && gs.TryGetDouble(out var gcd) && sheet.Cast > 0 && Math.Abs(gcd - sheet.Recast) > 0.01)
                    SheetMismatches.Add($"{ability.Id} (Action {source}): rules gcdSeconds {gcd} vs sheet {sheet.Recast}");
            }
        Console.WriteLine($"SHEET actions {sheetActions.Count}; cast/recast mismatches against the rules data: {SheetMismatches.Count}");
        foreach (var m in SheetMismatches) Console.WriteLine("  SHEET MISMATCH " + m);
    }

    /// <summary>Checks only: the rules' own view of the player (abilities, element state, MP).</summary>
    public string DebugPlayer() => fields.Present(CharacterId) && fields.WorldOf(CharacterId).Snapshot().Actors.FirstOrDefault(p => p.Id == CharacterId) is { } me
        ? $"abilities [{string.Join(",", me.Abilities.Keys)}] AF{me.AstralFire} UI{me.UmbralIce} max{me.ElementalMaximum} MP {me.Mana}/{me.MaxMana}" : "absent";
    public string DebugActors() => fields.Present(CharacterId)
        ? string.Join("; ", fields.WorldOf(CharacterId).Snapshot().Actors.Select(p => $"{p.JobId} MP {p.Mana}/{p.MaxMana} AF{p.AstralFire} UI{p.UmbralIce}")) : "absent";
    public string SpawnSource() => fields.Territories.TryGetValue(territory, out var f) ? f.Spawns.FirstOrDefault()?.StatSource ?? "none" : "none";

    public double? SheetCastSeconds(int actionId) => sheetActions.TryGetValue(actionId, out var v) ? v.Cast : null;

    /// <summary>E9 checks/study only: the rules' snapshot of the character's field world (enmity tables, actors), or null.</summary>
    public CombatSnapshot? StudySnapshot() => fields.Present(CharacterId) ? fields.WorldOf(CharacterId).Snapshot() : null;

    public const string SelfTestNonce = "e8seed1";
    private bool heldLogged;
    public bool FieldHeld => !clientReady && fields.Present(CharacterId);
    private Vector3 startFeet; private double startFacing;
    private void RememberStart()
    {
        if (fields.Present(CharacterId) && fields.View(Career(), tick) is { } v)
        { startFeet = new((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z); startFacing = v.Self.Facing; }
    }

    /// <summary>Spot-check aid (--start-near-instance): stand near one dataset placement (open ground, line of sight).</summary>
    public void MoveNearInstance(long instance)
    {
        if (!fields.Present(CharacterId)) return;
        var field = fields.Territories[territory];
        var m = field.Spawns.FirstOrDefault(s => s.InstanceId == instance);
        if (m is null) { Say($"start-near-instance {instance}: not a placement of {territory}"); return; }
        var world = field.Map.Collision.World; var eye = new Vector3(0, 1.6f, 0);
        for (var d = 8; d <= 14; d += 3)
            for (var k = 0; k < 8; k++)
            {
                var dir = new Vector3((float)Math.Sin(k * Math.PI / 4), 0, (float)Math.Cos(k * Math.PI / 4));
                if (FieldTerritory.Stand(field.Map.Collision, m.Home + dir * d + new Vector3(0, 2, 0)) is not { } stand) continue;
                if (Math.Abs(stand.Y - m.Home.Y) > 3f || !world.HasLineOfSight(stand + eye, m.Home + eye)) continue;
                fields.SyncClientPosition(CharacterId, stand, Math.Atan2(m.Home.X - stand.X, m.Home.Z - stand.Z));
                Say($"start near instance {instance} {m.Name} (BNpcName {m.BNpcNameId}, Lv{m.Level}) home {m.Home} stand {stand}");
                return;
            }
        Say($"start-near-instance {instance}: no stand point");
    }

    /// <summary>No-input demo aid (--start-near-monster): stand 9 m from the nearest low-level monster, on grounded collision.</summary>
    public void MoveNearMonster()
    {
        if (!fields.Present(CharacterId) || fields.View(Career(), tick) is not { } v) return;
        var me = new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z);
        var field = fields.Territories[territory];
        // Live run e4b (2026-12-06): standing 9 m "away" from the nearest spawn put a town-gate pillar between the player
        // and the monster, and the client refused its own queued cast with "target not in line of sight". Now: skip spawns
        // near the arrival (the gate), try eight bearings, and require collision line of sight at eye height plus open
        // ground (sight 12 m in every bearing) so the camera can see the fight.
        var world = field.Map.Collision.World;
        var eye = new Vector3(0, 1.6f, 0);
        // E7: a placement near the character's own level (owner direction: Lv1-3 monsters died to same-level allies before the
        // player's first cast landed). Levels L-2..L+1 first, then the closest level; nearest to the arrival within that.
        var me0 = Career(); var lv = me0.Progress.TryGetValue(me0.SelectedJobId, out var jpl) ? jpl.Level : 1;
        var best = field.Spawns.Select(s => s.Level).Distinct().OrderBy(l => l >= lv - 2 && l <= lv + 1 ? 0 : 1).ThenBy(l => Math.Abs(l - lv)).ToList();
        var band = best.Where(l => l >= lv - 2 && l <= lv + 1).ToHashSet();
        if (band.Count == 0 && best.Count > 0) band.Add(best[0]);
        Say($"start-near-monster: character Lv{lv}, placement levels {string.Join(",", band.OrderBy(l => l))}");
        int Low(FieldSpawn s) => field.Spawns.Count(o => o.Level < lv - 3 && Vector3.Distance(o.Home, s.Home) < 30);
        foreach (var m in field.Spawns.Where(s => band.Contains(s.Level) && Vector3.Distance(s.Home, me) > 35).OrderBy(Low).ThenBy(s => Vector3.DistanceSquared(s.Home, me)).Take(60))
            for (var k = 0; k < 8; k++)
            {
                var dir = new Vector3((float)Math.Sin(k * Math.PI / 4), 0, (float)Math.Cos(k * Math.PI / 4));
                if (FieldTerritory.Stand(field.Map.Collision, m.Home + dir * 9 + new Vector3(0, 2, 0)) is not { } stand) continue;
                if (Math.Abs(stand.Y - m.Home.Y) > 2.5f || !world.HasLineOfSight(stand + eye, m.Home + eye)) continue;
                var open = true;
                for (var j = 0; j < 8 && open; j++)
                    open = world.HasLineOfSight(stand + eye, stand + eye + new Vector3((float)Math.Sin(j * Math.PI / 4), 0, (float)Math.Cos(j * Math.PI / 4)) * 12);
                if (!open) continue;
                var facing = Math.Atan2(m.Home.X - stand.X, m.Home.Z - stand.Z);
                fields.SyncClientPosition(CharacterId, stand, facing);
                Say($"start near {m.Name} (BNpcName {m.BNpcNameId}, Lv{m.Level}) at {stand}");
                return;
            }
        Say("start-near-monster: no open stand point found; staying at the arrival");
    }

    /// <summary>E7 test aid (--test-career-level N): raise the character's career level to N with the project's own career EXP
    /// grant (RunService.GrantCareerExperience, 100*level per level). Only for experiment saves under state/original-client-runs
    /// (refused for the owner's state/original-client); used to see the client's 2/3-stack element gauge (rules ElementalMaximum:
    /// 2 from Lv20, 3 from Lv35). Not a balance change; logged.</summary>
    private void GrantTestLevel()
    {
        if (a.TestCareerLevel <= 0 || runs.GetCharacter(Owner, CharacterId).Run is not null) return;
        if (!a.StateDir.Replace('\\', '/').Contains("/state/original-client-runs/", StringComparison.Ordinal) &&
            !Path.GetFileName(a.StateDir).StartsWith("of-selftest-", StringComparison.Ordinal))   // E8: the self-test's own temp save
        { Console.WriteLine("TEST LEVEL refused: only for state/original-client-runs/<name>"); return; }
        var c = Career(); var job = c.SelectedJobId;
        var p = c.Progress.TryGetValue(job, out var jp) ? jp : null;
        var level = p?.Level ?? 1; long exp = p?.Experience ?? 0, need = 0;
        for (var l = level; l < a.TestCareerLevel; l++) need += RunService.CareerExperienceToNext(l);
        need -= exp;
        if (need <= 0) return;
        runs.GrantCareerExperience(Op("test-level"), job, need);
        var after = Career().Progress[job];
        Console.WriteLine($"TEST LEVEL {job} {level} -> {after.Level} (+{need} career EXP, test aid --test-career-level {a.TestCareerLevel})");
    }

    private Operation Op(string what) => new($"of-{what}-{tick}-{++op}", Owner, CharacterId);
    private Career Career() => runs.GetCharacter(Owner, CharacterId).Career;

    private void EnterTerritory(int id)
    {
        if (fields.IsField(id))
        {
            if (fields.Present(CharacterId) && fields.TerritoryOf(CharacterId) == id) { territory = id; return; }
            var profile = runs.GetCharacter(Owner, CharacterId);
            if (profile.Run is { Mode: RunMode.Field }) fields.Resume(profile, tick);
            // E5 implementation_choice: V3.1 freezes draft eligibility at run entry (RunService PermanentLevelAtEntry), so a field
            // run resumed from an earlier session would never offer actions unlocked by the levels gained since. A new host
            // session that finds such a run ends it (career EXP was already credited per kill; the position is kept) and starts
            // a fresh field run at the saved spot, so e.g. Fire (THM Lv2) can be offered and cast.
            if (fields.Present(CharacterId) && runs.GetCharacter(Owner, CharacterId) is { Run: { Mode: RunMode.Field } old } p2 &&
                p2.Career.Progress.TryGetValue(p2.Career.SelectedJobId, out var lv) && (old.PermanentLevelAtEntry < lv.Level || lv.Level < a.TestCareerLevel))
            {
                fields.Leave(CharacterId, "original-front-new-session", tick);
                GrantTestLevel();          // career EXP can only change outside a run (RunService.RequireOutsideRun)
                fields.Resume(runs.GetCharacter(Owner, CharacterId), tick);
                Console.WriteLine($"FIELD RUN restarted: entry level {old.PermanentLevelAtEntry} < career level {lv.Level} (new session)");
            }
            if (!fields.Present(CharacterId) || fields.TerritoryOf(CharacterId) != id)
            {
                if (fields.Present(CharacterId)) fields.Leave(CharacterId, "original-front-reenter", tick);
                fields.EnterAtArrival(Career(), id, tick, null);
            }
            territory = id;
            ApplyCompanions();
        }
        else if (territories.Maps.TryGetValue(id, out var town))
        {
            if (fields.Present(CharacterId)) fields.Leave(CharacterId, "original-front-town", tick);
            if (wantAllies) { wantAllies = false; Say("allies leave: entered a town"); }
            territory = id;
            var at = Career().TownLocation;
            if (at is { } saved && saved.TerritoryId == id) { townFeet = new((float)saved.X, (float)saved.Y, (float)saved.Z); townFacing = saved.Facing; }
            else { var pop = town.Pops.Values.First(); townFeet = pop.Position; townFacing = pop.Facing; }
            townArmed = town.Exits.All(e => !e.Contains(townFeet + new Vector3(0, 0.9f, 0)));
        }
        else throw new ArgumentException("territory not served: " + id);
    }

    private void ApplyCompanions()
    {
        if (!fields.Present(CharacterId)) return;
        Command("territory-companions", new { enabled = wantAllies });
        Command("territory-auto", new { enabled = Auto });
    }

    private object? Command(string kind, object args)
    {
        try
        {
            return fields.Command(Career(), Op(kind), kind, JsonSerializer.SerializeToElement(args), tick, out var result) ? result : null;
        }
        catch (RuleException e) { Say($"{kind} refused: {e.Code} {e.Message}"); return null; }
    }

    private void Say(string text) { Log.Add(text); Emit(new { type = "log", text }); }
    private void Emit(object message) { lock (gate) outbox.Add(JsonSerializer.Serialize(message, json)); }

    public List<string> Drain() { lock (gate) { var copy = outbox.ToList(); outbox.Clear(); return copy; } }

    // ------------------------------------------------------------------------------------------------ front -> rules
    public void Handle(JsonObject m)
    {
        var type = (string?)m["type"] ?? "";
        switch (type)
        {
            case "hello":
                shown.Clear(); shownStatus.Clear(); partyKey = ""; shownGauge = (-1, 0, 0, 0, false, false, 0); clientReady = false;
                eventCursor = fields.Present(CharacterId) ? fields.WorldOf(CharacterId).LastEventSequence : 0;
                EmitEntered("entered");
                break;
            case "sync":
                // The front attached this zone connection (PlayerSpawn sent): everything visible is (re)sent by the next diff.
                shown.Clear(); shownStatus.Clear(); partyKey = ""; shownGauge = (-1, 0, 0, 0, false, false, 0);
                break;
            case "ready":
                // E5: the client finished loading (FinishZoning trigger): auto-engage may start.
                clientReady = true;
                break;
            case "pos":
            {
                var feet = new Vector3((float)(double)m["x"]!, (float)(double)m["y"]!, (float)(double)m["z"]!);
                var rot = (double?)m["rot"] ?? 0;
                // E10: the rules walk the human while roaming; the client's reports of those ActorSetPos warps keep arriving for a moment
                // after the walk ends (e10b: two "relocated" cancels 0.3 s after roam-end), so they are ignored for 1.5 s more
                if (roam is not null && !roamNative || tick < roamPosQuietUntil) { roamIgnoredPos++; break; }
                // E10 (e10c: two more "relocated" cancels 1.7 s after roam-end): the client stands still while it casts (no input on this
                // route), so a small difference between its report and the rules' position during a cast is the ground snap of the last
                // ActorSetPos, not a walk; it is applied after the cast (the client repeats its position) instead of cancelling the cast
                if (fields.Present(CharacterId) && fields.WorldOf(CharacterId).IsCasting(CharacterId) && fields.View(Career(), tick) is { } pv &&
                    Math.Sqrt((pv.Self.X - feet.X) * (pv.Self.X - feet.X) + (pv.Self.Z - feet.Z) * (pv.Self.Z - feet.Z)) < 2.0 && Math.Abs(pv.Self.Y - feet.Y) < 3.0)
                { castPosDeferred++; break; }
                if (fields.Present(CharacterId)) fields.SyncClientPosition(CharacterId, feet, rot);
                else { townFeet = feet; townFacing = rot; }
                break;
            }
            case "command":
                RunCommand(((string?)m["name"] ?? "").Trim().ToLowerInvariant());
                break;
            case "request":
                Request((int)m["seq"]!, (int)m["actionId"]!, (string?)m["target"]);
                break;
            case "zonejump":
                ZoneJump((long)m["exitId"]!);
                break;
            case "confirm":
                Confirm(m);
                break;
            case "intent-failed":
                if (fields.Present(CharacterId) && (string?)m["intent"] is { } failed)
                {
                    fields.WorldOf(CharacterId).DropIntent(CharacterId, failed, "client:" + ((string?)m["reason"] ?? "no-request"));
                    Console.WriteLine($"TIMELINE intent-failed {failed} {(string?)m["reason"]} tick {tick}");
                }
                break;
        }
    }

    private void RunCommand(string name)
    {
        switch (name)
        {
            case "recruit":
                wantAllies = true; ApplyCompanions(); Say("recruit: allies join (rules: territory-companions on)"); break;
            case "disband":
                wantAllies = false; ApplyCompanions(); Say("disband: allies leave"); break;
            case "auto on" or "auto":
                Auto = true; ApplyCompanions(); Say("auto-battle on"); break;
            case "auto off" or "manual":
                Auto = false; ApplyCompanions(); Say("auto-battle off (manual)"); break;
            case "engage":
                Command("territory-engage", new { }); break;
            case "goto level":
                // E7: the no-input start rule again from here (a placement at the character's level)
                MoveNearMonster();
                if (fields.View(Career(), tick) is { } lv0)
                    Emit(new { type = "warp", x = lv0.Self.X, y = lv0.Self.Y, z = lv0.Self.Z, rot = lv0.Self.Facing, reason = "goto level" });
                break;
            case var g when g.StartsWith("goto ", StringComparison.Ordinal) && long.TryParse(g[5..].Trim(), out var instance):
                // E5 spot-check aid: stand near one dataset placement and move the client there (ActorSetPos).
                MoveNearInstance(instance);
                if (fields.View(Career(), tick) is { } gv)
                    Emit(new { type = "warp", x = gv.Self.X, y = gv.Self.Y, z = gv.Self.Z, rot = gv.Self.Facing, reason = "goto " + instance });
                break;
            case var h when (h.StartsWith("test hurt ", StringComparison.Ordinal) || h.StartsWith("test down ", StringComparison.Ordinal)) &&
                            fields.Present(CharacterId):
            {
                // E9 TEST AID (labelled; never used by the acceptance run): an ally (by job id) to 35 % HP or down, so the healer's
                // heal on a damaged ally and the raise of a downed ally can be captured on the client. Not a combat rule.
                var job = h[10..].Trim().ToUpperInvariant();
                var w = fields.WorldOf(CharacterId);
                if (w.Snapshot().Actors.FirstOrDefault(x => x.Id != CharacterId && x.JobId == job && x.Health > 0) is not { } ally)
                { Say("test aid: no living ally " + job); break; }
                var hp = h.StartsWith("test down", StringComparison.Ordinal) ? 0 : (int)(ally.MaxHealth * 0.35);
                w.SetHealthForTestAid(ally.Id, hp);
                Say($"TEST AID {h}: {ally.Id} HP {ally.Health} -> {hp}");
                Console.WriteLine($"TIMELINE test-aid {h} {ally.Id} hp {ally.Health}->{hp} tick={tick} hostT={Now():F3}");
                break;
            }
            case "test down-player" when fields.Present(CharacterId):
            {
                // E10 TEST AID (labelled): the player to HP 0 (the same downed path as a monster's hit), for the native fall and
                // stand-up presentation (bridge --bridge-native-player-death). Not a combat rule.
                var w = fields.WorldOf(CharacterId);
                var me = w.Snapshot().Actors.First(x => x.Id == CharacterId);
                w.SetHealthForTestAid(CharacterId, 0);
                Say($"TEST AID {name}: player HP {me.Health} -> 0");
                Console.WriteLine($"TIMELINE test-aid {name} {CharacterId} hp {me.Health}->0 tick={tick} hostT={Now():F3}");
                break;
            }
            // E10 TEST AIDS (labelled; never in an acceptance run). Each waits until the party is fighting (an engaged monster) so the
            // condition happens inside a real fight, then fires once and writes TIMELINE test-aid.
            case var h when h.StartsWith("test hurt-engaged ", StringComparison.Ordinal) || h == "test fire3low" || h == "test refuse-target":
                pendingAids.Add(h); Say("test aid armed (fires in the next fight): " + h); break;
            default:
                Say("unknown command " + name); break;
        }
        Emit(new { type = "mode", auto = Auto, allies = wantAllies });
    }

    private readonly List<string> pendingAids = [];
    private readonly List<string> testDrops = [];
    private int refuseTargetLeft; private string? refuseTarget;

    /// <summary>E10: fires armed test aids once the party is in a fight (see RunCommand). Labelled in the log; not a combat rule.</summary>
    private void FireTestAids()
    {
        if (pendingAids.Count == 0 || !fields.Present(CharacterId) || !fields.InCombat(CharacterId)) return;
        var w = fields.WorldOf(CharacterId);
        var snap = w.Snapshot();
        if (!snap.Enemies.Any(e => e.Health > 0 && e.EnmityByActor is { Count: > 0 })) return;
        foreach (var h in pendingAids.ToArray())
        {
            if (h.StartsWith("test hurt-engaged ", StringComparison.Ordinal))
            {
                var job = h["test hurt-engaged ".Length..].Trim().ToUpperInvariant();
                if (snap.Actors.FirstOrDefault(x => x.Id != CharacterId && x.JobId == job && x.Health > 0) is not { } ally) continue;
                var hp = (int)(ally.MaxHealth * 0.35);
                w.SetHealthForTestAid(ally.Id, hp);
                Console.WriteLine($"TIMELINE test-aid {h} {ally.Id} hp {ally.Health}->{hp} tick={tick} hostT={Now():F3}");
            }
            else if (h == "test fire3low")
            {
                var me = snap.Actors.First(x => x.Id == CharacterId);
                if (me.AstralFire < 3 || me.Cast is not null) continue;      // wait for Astral Fire III between casts
                w.SetResourcesForTestAid(CharacterId, 3200, true);
                Console.WriteLine($"TIMELINE test-aid {h} mp {me.Mana}->3200 firestarter on AF{me.AstralFire} tick={tick} hostT={Now():F3}");
            }
            else if (h == "test refuse-target")
            {
                refuseTargetLeft = 2; refuseTarget = null;
                Console.WriteLine($"TIMELINE test-aid {h}: the next 2 player intents on one enemy are reported as not requested (simulated client refusal) tick={tick} hostT={Now():F3}");
            }
            else continue;
            pendingAids.Remove(h);
            Say("TEST AID fired: " + h);
        }
    }

    // ------------------------------------------------------------------ E10 item 2: automatic roaming (opt-in, --roam)
    /// <summary>implementation_choice (rule original-front-roam-v1): with --roam, auto-battle on and no fight, when no monster of level
    /// L-3 or higher is inside the 24 m engage pick for <see cref="RoamIdleSeconds"/>, the rules walk the human (field "move" input,
    /// the rules' collision mover) towards the nearest such idle monster within <see cref="RoamRadius"/> m, stopping
    /// <see cref="RoamStandOff"/> m short of it; the unmodified client is moved along by ActorSetPos every 0.1 s (no client walk
    /// animation: a recorded gap). The companions follow in formation. Client position reports are ignored while roaming.
    /// Ends at the stand point, in a fight, after 30 s or when stuck (that monster is skipped for 60 s).</summary>
    public const double RoamRadius = 300, RoamStandOff = 18, RoamIdleSeconds = 0.5, ChainPullRadius = 50;
    private (double X, double Z, string Id, long Started)? roam;
    private bool roamNative;
    private long idleSince, roamProgressAt, roamIgnoredPos, roamPosQuietUntil, castPosDeferred; private double roamLastD;
    private readonly Dictionary<string, long> roamSkip = new(StringComparer.Ordinal);
    private string? roamLastId; private int roamRepeats;
    public bool Roaming => roam is not null;

    private void RoamStep()
    {
        if (!a.Roam) return;
        if (Auto && clientReady && fields.Present(CharacterId) && fields.InCombat(CharacterId) && !playerDown) { Approach(); idleSince = tick; return; }
        var engaged = !Auto || !clientReady || !fields.Present(CharacterId) || fields.InCombat(CharacterId) || playerDown;
        if (engaged) { if (roam is not null) StopRoam("fight or paused"); idleSince = tick; return; }
        if (fields.View(Career(), tick) is not { } v) return;
        var c = Career(); var lv = c.Progress.TryGetValue(c.SelectedJobId, out var jp) ? jp.Level : 1;
        double D(double x, double z) => Math.Sqrt((x - v.Self.X) * (x - v.Self.X) + (z - v.Self.Z) * (z - v.Self.Z));
        if (roam is null)
        {
            if (tick - idleSince < RoamIdleSeconds * CombatWorld.TicksPerSecond) return;
            // auto-engage handles a monster it can pick (24 m, same ground, line of sight); one inside 24 m without sight is walked to
            if (EngagePickId() is not null) return;
            // E10: the whole spawn table (FieldWorlds.NearestIdleMonster), not only the 70 m interest set the view carries
            var found = fields.NearestIdleMonster(CharacterId, lv - 3, RoamRadius, FieldWorlds.EngageVerticalLimit,
                id => roamSkip.TryGetValue(id, out var until) && until > tick);
            if (found is not { } pick) { if (tick % 600 == 0) Console.WriteLine($"ROAM tick {tick}: no idle monster of Lv{lv - 3}+ within {RoamRadius} m"); return; }
            var d = Math.Max(0.1, D(pick.X, pick.Z));
            var off = d > RoamStandOff + 1 ? RoamStandOff : (d > 7 ? 6 : d / 2);
            var gx = pick.X + (v.Self.X - pick.X) / d * off; var gz = pick.Z + (v.Self.Z - pick.Z) / d * off;
            // a monster walked to twice without auto-engage picking it (no line of sight, other ground) is skipped for 60 s
            roamRepeats = pick.Id == roamLastId ? roamRepeats + 1 : 0; roamLastId = pick.Id;
            if (roamRepeats >= 2) { roamSkip[pick.Id] = tick + 60 * CombatWorld.TicksPerSecond; roamRepeats = 0; return; }
            roam = (gx, gz, pick.Id, tick); roamProgressAt = tick; roamLastD = D(gx, gz);
            StartNativeMove(v, gx, pick.Y, gz, "roam");
            Console.WriteLine($"TIMELINE roam-start to {pick.Id} '{pick.Name}' Lv{pick.Level} at {d:F1} m, stand point ({gx:F1},{gz:F1}) tick={tick} hostT={Now():F3}");
            Say($"roam: walking to {pick.Name} ({d:F0} m)");
        }
        WalkStep(v, c);
    }

    /// <summary>E10 (original-front-roam-v1, same switch): in a fight, when no engaged monster has been inside the player's reach
    /// (20 m, the rules' line of sight) for 2 s and the player is not casting, the human walks towards the nearest engaged monster
    /// until 16 m from it (e.g. the tank pulled it out of range). Offline study 138 Lv44: a 19 s stall with an engaged monster.</summary>
    private long outOfReachSince, approachBlockedUntil;
    private readonly Dictionary<string, (int Hp, long Since, double Dist)> untouched = new(StringComparer.Ordinal);
    public const double ApproachReach = 20, ApproachStandOff = 16;
    private void Approach()
    {
        if (fields.View(Career(), tick) is not { } v) return;
        var w = fields.WorldOf(CharacterId);
        var snap = w.Snapshot();
        double D(double x, double z) => Math.Sqrt((x - v.Self.X) * (x - v.Self.X) + (z - v.Self.Z) * (z - v.Self.Z));
        var engaged = snap.Enemies.Where(e => e.Health > 0 && e.EnmityByActor is { Count: > 0 }).ToList();
        // an engaged monster that has not lost HP for 12 s (no party member can hit it: it cannot path to the party, or a wall the
        // rules see blocks every line; offline study 138 (-868,918) seeds 1/4: 19 s at 24.9 m, 70 s at 15.7 m) is dropped: it walks home
        foreach (var e in engaged)
        {
            var de = D(e.Position.X, e.Position.Z);
            // reset while it loses HP or is still closing in (a chain-pulled monster running to the party)
            if (!untouched.TryGetValue(e.Id, out var u) || u.Hp != e.Health || de < u.Dist - 2) untouched[e.Id] = (e.Health, tick, de);
            else if (tick - u.Since > 12 * CombatWorld.TicksPerSecond &&
                     fields.DisengageUnreachable(CharacterId, e.Id, tick))
            {
                untouched.Remove(e.Id);
                roamSkip[e.Id] = tick + 180 * CombatWorld.TicksPerSecond;      // not pulled again for 3 min
                Console.WriteLine($"TIMELINE disengage-unreachable {e.Id} hp {e.Health}/{e.MaxHealth} at {D(e.Position.X, e.Position.Z):F1} m tick={tick} hostT={Now():F3}");
            }
        }
        var me = snap.Actors.FirstOrDefault(x => x.Id == CharacterId);
        if (me is null || me.Cast is not null || w.PendingIntent(CharacterId) is not null)
        { if (roam is { Id: "approach" }) StopRoam("casting"); outOfReachSince = tick; return; }
        if (roam is { } r && r.Id != "approach") StopRoam("fight");
        bool Sees(CombatEnemySnapshotPoint p) => fields.Territories.TryGetValue(territory, out var ft) && ft.Map.Collision.World.HasLineOfSight(
            new Vector3((float)v.Self.X, (float)v.Self.Y + 1.6f, (float)v.Self.Z), new Vector3((float)p.X, (float)p.Y + 1.4f, (float)p.Z));
        var points = engaged.Select(e => new CombatEnemySnapshotPoint(e.Position.X, e.Position.Z, e.Position.Y)).ToList();
        if (points.Count == 0 || points.Any(p => D(p.X, p.Z) <= ApproachReach && Sees(p)))
        { if (roam is { Id: "approach" }) StopRoam("in reach"); outOfReachSince = tick; return; }
        if (roam is null)
        {
            // one approach per 10 s at most: a monster still unseen after one walk (e.g. under water) is left to the party
            if (tick - outOfReachSince < 2 * CombatWorld.TicksPerSecond || tick < approachBlockedUntil) return;
            approachBlockedUntil = tick + 10 * CombatWorld.TicksPerSecond;
            var p = points.OrderBy(q => D(q.X, q.Z)).First();
            var d = Math.Max(0.1, D(p.X, p.Z));
            var gx = p.X + (v.Self.X - p.X) / d * ApproachStandOff; var gz = p.Z + (v.Self.Z - p.Z) / d * ApproachStandOff;
            if (d <= ApproachStandOff + 1) { gx = p.X; gz = p.Z; }      // in range but not seen: walk at it
            roam = (gx, gz, "approach", tick); roamProgressAt = tick; roamLastD = D(gx, gz);
            StartNativeMove(v, gx, p.Y, gz, "approach");
            Console.WriteLine($"TIMELINE roam-start approach engaged monster at {d:F1} m (none in {ApproachReach} m with sight for 2 s) tick={tick} hostT={Now():F3}");
        }
        WalkStep(v, Career());
    }

    /// <summary>E10 stutter fix (implementation_choice): the stand point is grounded on the rules' collision
    /// (FieldTerritory.Stand) and sent once as a native client move ("moveto" -> bridge ACS 0x751 -> the client's own MoveTo: run
    /// animation, camera, its own UpdatePosition reports, which the rules take as the position). Without a ground point, or with
    /// --warp-move, the E10 rules walk with ActorSetPos snaps every 0.1 s is used.</summary>
    private void StartNativeMove(FieldWorldView v, double gx, double gyHint, double gz, string why)
    {
        roamNative = false;
        if (!a.NativeMove || !fields.Territories.TryGetValue(territory, out var ft)) return;
        var top = (float)Math.Max(gyHint, v.Self.Y) + 4f;
        if (FieldTerritory.Stand(ft.Map.Collision, new Vector3((float)gx, top, (float)gz)) is not { } stand) return;
        roamNative = true;
        var rot = Math.Atan2(stand.X - v.Self.X, stand.Z - v.Self.Z);
        Emit(new { type = "moveto", x = stand.X, y = stand.Y, z = stand.Z, rot, reason = why });
    }

    private void WalkStep(FieldWorldView v, Career c)
    {
        double D(double x, double z) => Math.Sqrt((x - v.Self.X) * (x - v.Self.X) + (z - v.Self.Z) * (z - v.Self.Z));
        var (tx, tz, id, started) = roam!.Value;
        var left = D(tx, tz);
        if (left < (roamNative ? 1.5 : 1.0)) { StopRoam("arrived"); return; }
        if (tick - started > 40 * CombatWorld.TicksPerSecond) { roamSkip[id] = tick + 60 * CombatWorld.TicksPerSecond; StopRoam("timeout"); return; }
        if (left < roamLastD - 0.5) { roamLastD = left; roamProgressAt = tick; }
        else if (tick - roamProgressAt > (roamNative ? 3 : 2) * CombatWorld.TicksPerSecond) { roamSkip[id] = tick + 60 * CombatWorld.TicksPerSecond; StopRoam("stuck"); return; }
        if (roamNative) return;      // the client runs by itself; its position reports move the rules' actor
        try
        {
            fields.Command(c, Op("roam"), "move", JsonSerializer.SerializeToElement(new { x = (tx - v.Self.X) / left, z = (tz - v.Self.Z) / left }), tick, out _);
        }
        catch (RuleException e) { StopRoam("move refused " + e.Code); return; }
        if (tick % 6 == 0) Emit(new { type = "warp", x = v.Self.X, y = v.Self.Y, z = v.Self.Z, rot = v.Self.Facing, reason = "roam" });
    }

    private readonly record struct CombatEnemySnapshotPoint(double X, double Z, double Y);

    /// <summary>E10 (rule original-front-chain-pull-v1, implementation_choice, with --roam): when the last engaged monster is below 50%
    /// HP, the next idle monster of level L-3+ within ChainPullRadius 50 m (same ground, the rules' line of sight from the player) is engaged:
    /// a far one (>24 m) at once, a near one when the last is below half HP; engaged monsters nobody hit for 4 s do not count; at most
    /// 3 engaged; a monster dropped as unreachable is not pulled for 3 min. It
    /// becomes the player's target, so the next hardcast has a target that lives long enough and the fight continues. Offline
    /// study 138 Lv44 seed 3: every stall of 3-6 s was the party finishing one monster while elemental-overkill-guard-v2 held
    /// the player's hardcast.</summary>
    private long nextChainAt;
    private void ChainPull()
    {
        if (!a.Roam || !Auto || tick < nextChainAt || !fields.Present(CharacterId) || !fields.InCombat(CharacterId)) return;
        nextChainAt = tick + CombatWorld.TicksPerSecond / 2;
        var snap = fields.WorldOf(CharacterId).Snapshot();
        var engagedAll = snap.Enemies.Where(e => e.Health > 0 && e.EnmityByActor is { Count: > 0 }).ToList();
        // an engaged monster nobody has hit for 4 s (still running in, or unreachable and about to be dropped) does not count:
        // the party needs one it can hit now
        var live = engagedAll.Where(e => !untouched.TryGetValue(e.Id, out var u) || tick - u.Since < 4 * CombatWorld.TicksPerSecond).ToList();
        if (live.Count > 1 || engagedAll.Count >= 3 || fields.View(Career(), tick) is not { } v) return;
        var c = Career(); var lv = c.Progress.TryGetValue(c.SelectedJobId, out var jp) ? jp.Level : 1;
        var found = fields.NearestIdleMonster(CharacterId, lv - 3, ChainPullRadius, FieldWorlds.EngageVerticalLimit,
            id => roamSkip.TryGetValue(id, out var until) && until > tick);
        if (found is not { } pick) return;
        var d = Math.Sqrt((pick.X - v.Self.X) * (pick.X - v.Self.X) + (pick.Z - v.Self.Z) * (pick.Z - v.Self.Z));
        // a near one is pulled when the last engaged monster is below half HP; a far one (it needs time to run in) at once
        if (live.Count == 1 && d <= 24 && live[0].Health > live[0].MaxHealth * 0.5) return;
        if (engagedAll.Count == 0) return;      // nothing engaged: auto-engage / roaming
        // the same line of sight the engage pick and the rules use; one without it is skipped for 60 s
        if (fields.Territories.TryGetValue(territory, out var ft) && !ft.Map.Collision.World.HasLineOfSight(
                new Vector3((float)v.Self.X, (float)v.Self.Y + 1.6f, (float)v.Self.Z), new Vector3((float)pick.X, (float)pick.Y + 1.4f, (float)pick.Z)))
        { roamSkip[pick.Id] = tick + 60 * CombatWorld.TicksPerSecond; return; }
        if (!fields.EngageFar(CharacterId, pick.Id, tick)) { roamSkip[pick.Id] = tick + 60 * CombatWorld.TicksPerSecond; return; }
        nextChainAt = tick + 3 * CombatWorld.TicksPerSecond;
        Console.WriteLine($"TIMELINE chain-pull {pick.Id} '{pick.Name}' Lv{pick.Level} at {d:F1} m (hittable {live.Count}, engaged {engagedAll.Count}) tick={tick} hostT={Now():F3}");
    }

    private void StopRoam(string why)
    {
        if (roam is null) return;
        roam = null; idleSince = tick;
        if (roamNative)
        {
            // the client already stands where it reports; no snap (and no quiet window: its reports are the truth)
            roamNative = false;
            Emit(new { type = "movestop", reason = "roam end: " + why });
            Console.WriteLine($"TIMELINE roam-end {why} native tick={tick} hostT={Now():F3}");
            return;
        }
        roamPosQuietUntil = tick + 3 * CombatWorld.TicksPerSecond / 2;
        if (fields.Present(CharacterId) && fields.View(Career(), tick) is { } v)
        {
            Emit(new { type = "warp", x = v.Self.X, y = v.Self.Y, z = v.Self.Z, rot = v.Self.Facing, reason = "roam end" });
            Console.WriteLine($"TIMELINE roam-end {why} at ({v.Self.X:F1},{v.Self.Z:F1}) tick={tick} hostT={Now():F3}");
        }
    }

    private void Request(int seq, int actionId, string? target)
    {
        if (!abilityByAction.TryGetValue(actionId, out var ability))
        {
            Emit(new { type = "result", seq, actionId, accepted = false, reason = "no-rule-ability" });
            return;
        }
        var r = Command("ability", new { abilityId = ability, targetId = target });
        var accepted = r is not null && JsonSerializer.SerializeToElement(r, json) is var e &&
            !(e.ValueKind == JsonValueKind.Object && e.TryGetProperty("accepted", out var ok) && ok.ValueKind == JsonValueKind.False);
        Emit(new { type = "result", seq, actionId, ability, accepted, reason = r is null ? "refused" : JsonSerializer.Serialize(r, json) });
    }

    // ------------------------------------------------------------------ E8 item 1: client-timed player casts
    /// <summary>Host wall clock in seconds (same clock as the Python front's time.time(), one machine).</summary>
    public static double Now() => DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() / 1000.0;
    public int Confirms { get; private set; }

    /// <summary>The client's own request (473) for a queued intent arrived at the front: the rules start the cast now.</summary>
    private void Confirm(JsonObject m)
    {
        var seq = (int)m["seq"]!; var actionId = (int)m["actionId"]!;
        var clientT = (double?)m["clientT"] ?? 0;
        if (!fields.Present(CharacterId) || !abilityByAction.TryGetValue(actionId, out var ability))
        { Emit(new { type = "confirmed", seq, actionId, accepted = false, reason = "no-rule-ability" }); return; }
        var world = fields.WorldOf(CharacterId);
        var (result, instance) = world.ConfirmIntent(CharacterId, ability, (string?)m["target"]);
        var me = world.Snapshot().Actors.FirstOrDefault(p => p.Id == CharacterId);
        var castSeconds = me?.Cast is { } c && c.InstanceId == instance ? (c.CompletesAt - c.StartedAt) / (double)CombatWorld.TicksPerSecond : 0;
        Confirms++;
        var hostT = Now();
        Console.WriteLine($"TIMELINE confirm seq={seq} action={actionId} intent={(string?)m["intent"]} instance={instance} accepted={result.Accepted} reason={result.Reason} " +
            $"clientReqT={clientT:F3} hostT={hostT:F3} lag={(hostT - clientT) * 1000:F0}ms tick={world.Tick} cast={castSeconds:F2}s mp={me?.Mana} AF{me?.AstralFire} UI{me?.UmbralIce}");
        Emit(new { type = "confirmed", seq, actionId, ability, intent = (string?)m["intent"], instance, accepted = result.Accepted, reason = result.Reason,
            castSeconds, sheetCastSeconds = SheetCastSeconds(actionId), hostT, fizzled = result.Reason == "fizzled" });
    }

    private void ZoneJump(long exitId)
    {
        if (fields.Present(CharacterId))
        {
            var map = territories.FieldMaps.TryGetValue(territory, out var f) ? f : null;
            var exit = map?.Exits.FirstOrDefault(e => e.InstanceId == exitId);
            if (exit is null) { Say($"zonejump {exitId}: not an exit of {territory}"); return; }
            // Put the human inside the box; the normal per-tick exit rule performs the transfer.
            fields.SyncClientPosition(CharacterId, exit.Matrix.Translation - new Vector3(0, 0.9f, 0), townFacing);
            return;
        }
        if (territories.Maps.TryGetValue(territory, out var town) && town.Exits.FirstOrDefault(e => e.InstanceId == exitId) is { } texit)
            TownExit(texit);
    }

    // ------------------------------------------------------------------------------------------------ tick + diff
    public void Tick()
    {
        tick++;
        if (!clientReady && fields.Present(CharacterId))
        {
            // E8 (e8a/e8b/e8c, implementation_choice): while the client is still loading (no FinishZoning yet) the field is held:
            // no monster moves, aggroes or hits the player and the rules decide nothing. e8b: monsters at the arrival hit the
            // loading player to 490/2970 HP and the first queue was refused (「目前狀態無法使用。」); e8c: the client took 46 s to
            // load and the whole fight was over before it could see it. Spawns and the party still go out (Diff).
            if (!heldLogged) { heldLogged = true; Console.WriteLine($"HOLD field until the client is ready (tick {tick})"); }
            if (tick % 2 == 0) Diff();
            return;
        }
        if (heldLogged && clientReady) { heldLogged = false; Console.WriteLine($"HOLD released: client ready (tick {tick})"); }
        fields.Tick(tick);
        if (fields.Present(CharacterId))
        {
            var now = fields.TerritoryOf(CharacterId)!.Value;
            if (now != territory) { territory = now; LeaveParty("left the territory"); ZoneChanged(); }
        }
        else if (fields.IsField(territory))
        {
            // The rules moved the character out of the field (walked into a town exit).
            var at = Career().TownLocation;
            if (at is not null && territories.Maps.ContainsKey(at.TerritoryId)) { EnterTerritory(at.TerritoryId); ZoneChanged(); }
        }
        else if (territories.Maps.TryGetValue(territory, out var town))
        {
            var exit = town.Exits.FirstOrDefault(e => e.Contains(townFeet + new Vector3(0, 0.9f, 0)));
            if (exit is null) townArmed = true;
            else if (townArmed) TownExit(exit);
        }
        if (a.ClientTimed && fields.Present(CharacterId))
        {
            var w = fields.WorldOf(CharacterId);
            if (!w.IsClientTimed(CharacterId)) { w.SetClientTimed(CharacterId, true); Console.WriteLine($"CLIENT-TIMED player casts on (tick {tick})"); }
        }
        // E8: every 2 ticks (was 6): client-timed casts and their effects reach the front within 33 ms
        if (tick % 2 == 0) Diff();
        if (a.AutoEngage && Auto && clientReady && fields.Present(CharacterId) && tick >= nextEngageTick && !fields.InCombat(CharacterId))
        {
            nextEngageTick = tick + 2 * CombatWorld.TicksPerSecond;
            try
            {
                fields.Command(Career(), Op("engage"), "territory-engage", JsonSerializer.SerializeToElement(EngageChoice()), tick, out var r);
                Console.WriteLine($"ENGAGE tick {tick}: {JsonSerializer.Serialize(r, json)}");
            }
            catch (RuleException e) { if (tick % 600 < 120) Console.WriteLine($"ENGAGE tick {tick}: {e.Code}"); }
        }
        FireTestAids();
        if (testDrops.Count > 0 && fields.Present(CharacterId))
        {
            foreach (var id in testDrops) fields.WorldOf(CharacterId).DropIntent(CharacterId, id, "client:no-request-testaid");
            testDrops.Clear();
        }
        ChainPull();
        RoamStep();
    }

    /// <summary>E7 implementation_choice (owner direction: fight monsters of the character's level so the player's own casts land):
    /// auto-engage takes the nearest living monster within 24 m (inside the client spell range) of level L-3 or higher, on the same ground (6 m height); only when
    /// there is none does the rules' own nearest-monster choice apply. No number is changed.</summary>
    public const double EngagePickRadius = 24;
    private object EngageChoice()
    {
        if (fields.View(Career(), tick) is not { } v) return new { };
        var c = Career(); var lv = c.Progress.TryGetValue(c.SelectedJobId, out var jp) ? jp.Level : 1;
        var pick = v.Monsters.Where(m => m.Health > 0 && m.Level >= lv - 3 && m.State != "dead" && m.State != "returning" && Math.Abs(m.Y - v.Self.Y) <= FieldWorlds.EngageVerticalLimit)
            .Select(m => (m, d: Math.Sqrt((m.X - v.Self.X) * (m.X - v.Self.X) + (m.Z - v.Self.Z) * (m.Z - v.Self.Z))))
            // e7b: a 30 m pick (the rules' TargetRadius) left the monster beyond the client's spell range (「目標在射程之外。」,
            // LogMessage 566: client range = Action range 25 m + both hitboxes, MEASURED 0x894b67); the standing player never closes in
            .Where(x => x.d <= EngagePickRadius).OrderBy(x => x.d).Select(x => x.m)
            // e7b: the client refused casts with 「看不到目標。」 (LogMessage 562, MEASURED sender path 0x894aa0); prefer a monster the
            // rules' collision also sees at eye height (the client's own collision can still differ when the monster moves)
            .FirstOrDefault(m => fields.Territories.TryGetValue(territory, out var ft) && ft.Map.Collision.World.HasLineOfSight(
                new Vector3((float)v.Self.X, (float)v.Self.Y + 1.6f, (float)v.Self.Z), new Vector3((float)m.X, (float)m.Y + 1.4f, (float)m.Z)));
        return pick is null ? new { } : new { targetId = pick.Id };
    }

    private string? EngagePickId() => JsonSerializer.SerializeToElement(EngageChoice()) is { ValueKind: JsonValueKind.Object } e &&
        e.TryGetProperty("targetId", out var id) ? id.GetString() : null;

    private void TownExit(TerritoryExit exit)
    {
        townArmed = false;
        if (fields.CanEnter(exit.DestinationTerritoryId, exit.DestinationPopId))
        {
            fields.EnterFromTown(Career(), exit.DestinationTerritoryId, exit.DestinationPopId!.Value, tick);
            territory = exit.DestinationTerritoryId;
            wantAllies = false; ApplyCompanions();
            ZoneChanged();
        }
        else Say($"exit {exit.InstanceId} -> {exit.DestinationTerritoryId}: destination not served");
    }

    private void LeaveParty(string why)
    {
        if (wantAllies) Say("allies leave: " + why);
        wantAllies = false; ApplyCompanions();
    }

    private void ZoneChanged()
    {
        shown.Clear(); shownStatus.Clear(); partyKey = ""; shownGauge = (-1, 0, 0, 0, false, false, 0); clientReady = false; RememberStart();
        eventCursor = fields.Present(CharacterId) ? fields.WorldOf(CharacterId).LastEventSequence : 0;
        EmitEntered("zone");
    }

    private void EmitEntered(string kind)
    {
        var career = Career();
        double x, y, z, rot; int hp = 0, mp = 0;
        if (fields.Present(CharacterId) && fields.View(career, tick) is { } v)
        { x = v.Self.X; y = v.Self.Y; z = v.Self.Z; rot = v.Self.Facing; hp = v.Self.Health; }
        else { x = townFeet.X; y = townFeet.Y; z = townFeet.Z; rot = townFacing; }
        if (fields.Present(CharacterId) && fields.WorldOf(CharacterId).Snapshot().Actors.FirstOrDefault(p => p.Id == CharacterId) is { } me)
        { hp = me.Health; mp = me.Mana; }
        Emit(new { type = kind, territory, x, y, z, rot, characterId = CharacterId, name = career.DisplayName, jobId = career.SelectedJobId,
            level = (career.Progress.TryGetValue(career.SelectedJobId, out var jp) ? jp.Level : 1), hp, mp, auto = Auto, allies = wantAllies });
    }

    private readonly List<CombatEvent> events = [];
    private readonly List<object> deferredIntents = [];

    private void Diff()
    {
        if (!fields.Present(CharacterId)) return;
        var career = Career();
        var v = fields.View(career, tick);
        if (v is null) return;
        var world = fields.WorldOf(CharacterId);
        var snap = world.Snapshot();
        var seen = new HashSet<string>(StringComparer.Ordinal) { CharacterId };
        // companions
        foreach (var c in v.Companions)
        {
            seen.Add(c.Id);
            var actor = snap.Actors.FirstOrDefault(p => p.Id == c.Id);
            // E6: a fighting ally faces its own target (the field view keeps the follow facing while the combat autopilot moves it)
            var facing = c.Facing;
            if (c.Fighting && actor?.TargetId is { } aim && snap.Enemies.FirstOrDefault(e => e.Id == aim) is { } foe)
            {
                var dx = foe.Position.X - actor.Position.X; var dy = foe.Position.Y - actor.Position.Y;
                if (dx * dx + dy * dy > 0.01) facing = Math.Round(Math.Atan2(dx, dy), 3);
            }
            Show(c.Id, "ally", c.X, c.Y, c.Z, facing, c.Health, c.MaxHealth, actor?.Mana ?? 0, 0, () => new
            {
                type = "spawn", id = c.Id, kind = "ally", name = c.Name, jobId = c.JobId, level = CompanionLevel(c.Id, c.JobId), hp = c.Health, hpMax = c.MaxHealth,
                mp = actor?.Mana ?? 0, mpMax = actor?.MaxMana ?? 0, x = c.X, y = c.Y, z = c.Z, rot = facing
            }, actor?.MaxMana ?? 0);
        }
        // monsters
        foreach (var m in v.Monsters)
        {
            if (shown.TryGetValue(m.Id, out var old) && old.Generation != m.Generation) { Despawn(m.Id); }
            seen.Add(m.Id);
            if (m.Health <= 0 && !shown.ContainsKey(m.Id)) continue;
            Show(m.Id, "enemy", m.X, m.Y, m.Z, m.Facing, m.Health, m.MaxHealth, 0, m.Generation, () => new
            {
                type = "spawn", id = m.Id, kind = "enemy", name = m.Name, bnpcName = m.BNpcNameId, bnpcBase = m.BNpcBaseId, level = m.Level,
                hp = m.Health, hpMax = m.MaxHealth, x = m.X, y = m.Y, z = m.Z, rot = m.Facing, scale = m.ModelScale, aggro = m.Aggro,
                generation = m.Generation
            });
        }
        // combat events before removals, so a monster killed this tick still exists for its effect and death
        world.EventsSince(eventCursor, events);
        eventCursor = world.LastEventSequence;
        foreach (var e in events) { Translate(e, snap); NoteStatusEvent(e); }
        foreach (var id in shown.Keys.Where(k => !seen.Contains(k)).ToList())
        {
            var s = shown[id];
            if (s.Dead && tick - s.DeadAt < 3 * CombatWorld.TicksPerSecond) continue;   // let the death animation play
            Despawn(id);
        }
        // player HP/MP
        if (snap.Actors.FirstOrDefault(p => p.Id == CharacterId) is { } me)
        {
            Show(CharacterId, "player", 0, 0, 0, 0, me.Health, me.MaxHealth, me.Mana, 0, null, me.MaxMana);
            // E6: the job gauge from the rules' own element state (the values used for damage and MP)
            var g = (me.AstralFire, me.UmbralIce, me.UmbralHearts, me.Polyglot, me.Paradox, me.EnochianActive, me.ElementalMaximum);
            if (g != shownGauge)
            {
                shownGauge = g;
                Emit(new { type = "gauge", jobId = me.JobId, astralFire = me.AstralFire, umbralIce = me.UmbralIce, umbralHearts = me.UmbralHearts,
                    polyglot = me.Polyglot, paradox = me.Paradox, enochian = me.EnochianActive, elementalMaximum = me.ElementalMaximum });
            }
        }
        PlayerDownAndProgress(snap);
        EmitStatuses(snap);
        foreach (var intent in deferredIntents) Emit(intent);
        deferredIntents.Clear();
        // party
        var key = string.Join(",", v.Companions.Select(c => c.Id));
        if (key != partyKey)
        {
            partyKey = key;
            Emit(new { type = "party", members = v.Companions.Select(c => new { id = c.Id, name = c.Name, jobId = c.JobId, level = CompanionLevel(c.Id, c.JobId) }).ToArray() });
        }
        if (v.InCombat != inCombat) { inCombat = v.InCombat; Emit(new { type = "combat", on = inCombat }); }
    }

    private void Show(string id, string kind, double x, double y, double z, double facing, int hp, int hpMax, int mp, int generation, Func<object>? spawn, int mpMax = 0)
    {
        if (!shown.TryGetValue(id, out var s))
        {
            s = new Shown { Kind = kind, X = x, Y = y, Z = z, Facing = facing, Hp = hp, HpMax = hpMax, Mp = mp, MpMax = mpMax, Generation = generation };
            shown[id] = s;
            if (spawn is not null) Emit(spawn());
            else Emit(new { type = "hp", id, hp, hpMax, mp, mpMax });
            return;
        }
        // E5: ActorMove only on change and at most every MoveTicks per actor (5 Hz); the final resting position is sent by the
        // first diff after the interval, because the shown position stays the last one sent.
        if (kind != "player" && tick - s.MoveAt >= MoveTicks &&
            (Math.Abs(s.X - x) > 0.05 || Math.Abs(s.Z - z) > 0.05 || Math.Abs(s.Y - y) > 0.3 || Math.Abs(s.Facing - facing) > 0.15))
        {
            s.X = x; s.Y = y; s.Z = z; s.Facing = facing; s.MoveAt = tick;
            Emit(new { type = "move", id, x, y, z, rot = facing });
        }
        if (s.Hp != hp || s.Mp != mp || s.HpMax != hpMax || s.MpMax != mpMax)
        {
            s.Hp = hp; s.Mp = mp; s.HpMax = hpMax; s.MpMax = mpMax;
            Emit(new { type = "hp", id, hp, hpMax, mp, mpMax });
        }
    }

    private (int, int, int, int, bool, bool, int) shownGauge = (-1, 0, 0, 0, false, false, 0);

    // ------------------------------------------------------------------ E7: native status icons (StatusEffectList on the front)
    /// <summary>TC Status rows for rules effects that the rules keep as plain fields or event side effects rather than data
    /// statuses. Every id is the TC Status row whose name equals the TC Action name (local Status/Action sheets, checked
    /// 2026-12-06): 昏亂 1203, 醒夢 1204, 即刻詠唱 167, 沉穩詠唱 160, 鐵壁 1191, 雷電 161, 中雷電 162, 勁風 143, 中勁風 144;
    /// 雲砧 3870 = Thunder's PrimaryCostType 10 status (MEASURED exe 0x89cffc). Durations are the rules' own values.</summary>
    private static readonly (string Suffix, int Status, bool OnTarget)[] RoleStatuses =
        [(".addle", 1203, true), (".lucid_dreaming", 1204, false), (".swiftcast", 167, false), (".surecast", 160, false), (".rampart", 1191, false)];
    private static readonly Dictionary<string, int> DotStatuses = new(StringComparer.Ordinal)
        { ["thm.thunder"] = 161, ["thm.thunder_ii"] = 162, ["cnj.aero"] = 143, ["cnj.aero_ii"] = 144 };
    public const int ThunderheadStatus = 3870;
    /// <summary>E9: 火苗 (TC Status 165, 「下次詠唱大火焰時不需要詠唱時間也不會消耗MP」). MEASURED exe: the client's cost function
    /// (0x89679c -> 0x864be0(165) -> cost 0) and cast-time function (0x8952ee -> 0 s) make Fire III (Action 152) free and instant
    /// only while the player has this status. The rules' Firestarter (actor.Firestarter) was never shown: e8b intents 38-46 (Fire
    /// III, AF3, MP 3600 &lt; the client's 2000 x 2) got 「MP不足。」 (LogMessage 568).</summary>
    public const int FirestarterStatus = 165;
    private readonly Dictionary<string, Dictionary<int, (long Until, string Source)>> eventStatuses = new(StringComparer.Ordinal);
    private readonly Dictionary<string, string> shownStatus = new(StringComparer.Ordinal);

    private static double GameplayNumber(AbilityDefinition ability, string key) =>
        ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;

    private void AddEventStatus(string target, int status, long until, string source)
    {
        if (!eventStatuses.TryGetValue(target, out var d)) eventStatuses[target] = d = [];
        d[status] = (until, source);
    }

    private void NoteStatusEvent(CombatEvent e)
    {
        if (e.AbilityId is null) return;
        AbilityDefinition ability;
        try { ability = catalog.Ability(e.AbilityId); } catch (Exception) { return; }
        if (e.Kind == "utility-used")
        {
            foreach (var (suffix, status, onTarget) in RoleStatuses)
            {
                if (!e.AbilityId.EndsWith(suffix, StringComparison.Ordinal)) continue;
                var seconds = GameplayNumber(ability, "durationSeconds");
                var who = onTarget ? e.TargetId : e.ActorId;
                if (seconds > 0 && who is not null) AddEventStatus(who, status, e.Tick + (long)(seconds * CombatWorld.TicksPerSecond), e.ActorId);
            }
        }
        else if (e.Kind == "damage" && e.TargetId is { } t && DotStatuses.TryGetValue(e.AbilityId, out var dot) && GameplayNumber(ability, "dotSeconds") is > 0 and var ds)
            AddEventStatus(t, dot, e.Tick + (long)(ds * CombatWorld.TicksPerSecond), e.ActorId);
    }

    /// <summary>Per shown actor: the rules' data statuses (ActorSnapshot.EffectStatuses with a TC SourceStatusId, on whichever
    /// actor or enemy they sit), the rules' Thunderhead/Lucid/Swiftcast fields and the event statuses above; emitted on change.</summary>
    private void EmitStatuses(CombatSnapshot snap)
    {
        var now = snap.Tick;
        var lists = new Dictionary<string, List<(int Status, long Until, string Source)>>(StringComparer.Ordinal);
        void Add(string target, int status, long until, string source)
        {
            if (!shown.ContainsKey(target) && target != CharacterId) return;
            if (!lists.TryGetValue(target, out var l)) lists[target] = l = [];
            if (l.Any(x => x.Status == status)) return;
            l.Add((status, until, source));
        }
        foreach (var actor in snap.Actors)
        {
            foreach (var st in actor.EffectStatuses ?? [])
                if (st.SourceStatusId > 0 && st.ExpiresAt > now) Add(st.TargetId, st.SourceStatusId, st.ExpiresAt, st.SourceId);
            if (actor.Thunderhead) Add(actor.Id, ThunderheadStatus, 0, actor.Id);
            if (actor.Firestarter) Add(actor.Id, FirestarterStatus, 0, actor.Id);
            if (actor.LucidUntil > now) Add(actor.Id, 1204, actor.LucidUntil, actor.Id);
        }
        foreach (var (target, d) in eventStatuses)
            foreach (var (status, (until, source)) in d)
                if (until > now) Add(target, status, until, source);
        foreach (var id in shown.Keys.Append(CharacterId).Distinct().ToList())
        {
            var l = lists.GetValueOrDefault(id) ?? [];
            var key = string.Join(";", l.OrderBy(x => x.Status).Select(x => $"{x.Status}:{x.Source}:{x.Until / CombatWorld.TicksPerSecond}"));
            if (shownStatus.GetValueOrDefault(id, "") == key) continue;
            shownStatus[id] = key;
            Emit(new { type = "status", id, statuses = l.OrderBy(x => x.Status).Select(x => new { statusId = x.Status, seconds = x.Until <= 0 ? 0 : Math.Round((x.Until - now) / (double)CombatWorld.TicksPerSecond, 1), source = x.Source }).ToArray() });
        }
        foreach (var gone in eventStatuses.Keys.Where(k => !shown.ContainsKey(k) && k != CharacterId).ToList()) eventStatuses.Remove(gone);
    }

    private void Despawn(string id) { shown.Remove(id); Emit(new { type = "despawn", id }); }

    public const int MoveTicks = CombatWorld.TicksPerSecond / 5;

    private int CompanionLevel(string id, string jobId)
    {
        try
        {
            var c = runs.GetCharacter(Owner, id).Career;
            if (c.Progress.TryGetValue(jobId, out var p) || c.Progress.TryGetValue(c.SelectedJobId, out p)) return p.Level;
        }
        catch (RuleException) { }
        var me = Career();
        return me.Progress.TryGetValue(me.SelectedJobId, out var jp) ? jp.Level : 1;
    }

    /// <summary>E5: player defeat (rules revive in place after FieldWorlds.ReviveTicks; this host then returns the character to
    /// its start point: implementation_choice, minimal), career EXP/level changes for the client, and draft offers. The original
    /// client has no draft UI on this route, so the human's offers are taken by the build preference exactly like the AI
    /// companions' (FieldWorlds.Reward): implementation_choice, logged.</summary>
    private void PlayerDownAndProgress(CombatSnapshot snap)
    {
        if (snap.Actors.FirstOrDefault(p => p.Id == CharacterId) is { } me)
        {
            if (me.Health <= 0 && !playerDown) { playerDown = true; Say("player defeated: the rules revive after " + FieldWorlds.ReviveTicks / CombatWorld.TicksPerSecond + " s out of combat"); }
            else if (me.Health > 0 && playerDown)
            {
                playerDown = false;
                fields.SyncClientPosition(CharacterId, startFeet, startFacing);
                Emit(new { type = "warp", x = startFeet.X, y = startFeet.Y, z = startFeet.Z, rot = startFacing, reason = "revived: return to the start point" });
                Say($"player revived: returned to the start point {startFeet}");
            }
        }
        var profile = runs.GetCharacter(Owner, CharacterId);
        var career = profile.Career;
        if (profile.Run is { Mode: RunMode.Field, Phase: RunPhase.Active } && profile.Run.Offers is not null)
        {
            var guard = 0;
            while (profile.Run?.Offers is { } offer && guard++ < 8)
            {
                var build = catalog.Build(profile.Run.BuildId);
                // implementation_choice (E5): first a real TC action the character does not own yet (its client hotbar/learn
                // message appears at that level), then the build preference as the AI companions use it.
                var owned = profile.Run.Abilities.Keys.ToHashSet(StringComparer.Ordinal);
                bool NewSheetAction(OfferOption o) => !owned.Contains(o.AbilityId) && catalog.Ability(o.AbilityId).SourceActionIds.Any(sheetActions.ContainsKey);
                var pick = offer.Options.OrderByDescending(NewSheetAction).ThenByDescending(o => build.Prefers(catalog.Ability(o.AbilityId)))
                    .ThenBy(o => o.AbilityId, StringComparer.Ordinal).First();
                var options = string.Join(",", offer.Options.Select(o => o.AbilityId));
                profile = runs.SelectAbility(Op("offer"), offer.Id, pick.AbilityId, pick.ReplacementRequired ? pick.ReplaceableAbilityIds[0] : null);
                Say($"draft offer [{options}]: took {pick.AbilityId} (implementation_choice: new TC action first, then build {profile.Run?.BuildId}; no draft UI on this route)");
            }
            fields.Sync(CharacterId);
        }
        if (career.Progress.TryGetValue(career.SelectedJobId, out var jp) && (jp.Level != shownLevel || jp.Experience != shownExp))
        {
            var gained = jp.Level == shownLevel ? jp.Experience - shownExp : 0;
            Emit(new { type = "level", jobId = career.SelectedJobId, level = jp.Level, oldLevel = shownLevel, exp = jp.Experience,
                expToNext = RunService.CareerExperienceToNext(jp.Level), gained, rule = "career-xp: RunService.CareerExperienceToNext (project), 40 per kill (FieldMonsterRules.CareerExperience)" });
            if (jp.Level != shownLevel) Say($"level {shownLevel} -> {jp.Level} ({career.SelectedJobId})");
            shownLevel = jp.Level; shownExp = jp.Experience;
        }
    }

    /// <summary>Self-test hook: translate one synthetic rules event (no world change).</summary>
    public void TranslateForTest(CombatEvent e) => Translate(e, null!);

    private void Translate(CombatEvent e, CombatSnapshot snap)
    {
        if (e.ActorId == CharacterId && e.Kind is "damage" or "cast-cancelled" or "cast-started" or "utility-used" or "cast-completed" or
                "cast-retargeted" or "cast-fizzling" or "cast-fizzled" or "confirm-retargeted" or "confirm-fizzled" or "client-refused-target")
            Console.WriteLine($"TIMELINE {e.Kind} {e.InstanceId} {e.AbilityId} action={e.SourceActionId} amount={e.Amount} tick={e.Tick} hostT={Now():F3} {e.Detail}" +
                (e.Kind is "cast-retargeted" or "confirm-retargeted" or "client-refused-target" ? $" target={e.TargetId}" : ""));
        switch (e.Kind)
        {
            case "cast-retargeted":
                // E10 client-cast-retarget-v1: the player's running cast continues on another enemy (its Effect names that one)
                Emit(new { type = "log", text = $"cast-retargeted {e.InstanceId} {e.AbilityId}: {e.Detail} removed -> {e.TargetId}" });
                break;
            case "cast-fizzled" when e.ActorId == CharacterId:
                // E10: the cast's target is gone and no other enemy is in reach: the client's own cast is answered with an Effect without
                // entries at its end (no ACS 700), the same seq as its request
                Emit(new { type = "effect", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, instance = e.InstanceId,
                    target = e.TargetId, amount = 0, heal = false, fizzled = true });
                break;
            case "client-refused-target":
                Emit(new { type = "log", text = $"client-refused-target {e.TargetId} ({e.AbilityId} x{e.Amount}, {e.Detail}): not offered for {CombatWorld.ClientRefusalBlockSeconds} s" });
                break;
            case "cast-started":
            {
                var seconds = e.ResolvesAt is { } r && e.CastStartedAt is { } s0 ? (r - s0) / (double)CombatWorld.TicksPerSecond : 0;
                Emit(new { type = "cast", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, target = e.TargetId,
                    castSeconds = seconds, sheetCastSeconds = SheetCastSeconds(e.SourceActionId), instance = e.InstanceId });
                break;
            }
            case "cast-intent" when e.ActorId == CharacterId && refuseTargetLeft > 0 && e.TargetId is { } rt && rt.StartsWith('m') &&
                                    (refuseTarget ?? rt) == rt:
                // E10 TEST AID `test refuse-target`: this intent never reaches the client; it is reported as not requested
                refuseTarget = rt; refuseTargetLeft--; testDrops.Add(e.InstanceId!);
                Console.WriteLine($"TIMELINE test-aid refuse-target {e.InstanceId} {e.AbilityId} target={rt} (not sent to the client) tick={e.Tick} hostT={Now():F3}");
                break;
            case "cast-intent":
                // E9: sent after this diff's HP/MP, gauge and status messages (Diff end), so the client evaluates the queued action
                // against the same MP, element state and statuses the rules used (order checked by the self-test)
                deferredIntents.Add(new { type = "intent", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, target = e.TargetId,
                    instance = e.InstanceId, gcd = e.Detail == "gcd", sheetCastSeconds = SheetCastSeconds(e.SourceActionId), hostT = Now() });
                Console.WriteLine($"TIMELINE intent {e.InstanceId} {e.AbilityId} action={e.SourceActionId} {e.Detail} tick={e.Tick} hostT={Now():F3}");
                break;
            case "client-refused":
                // E9 (rule client-refusal-lockout-v1): the client did not perform this ability N times in a row; the rules choose others
                Emit(new { type = "log", text = $"client-refused {e.AbilityId} action {e.SourceActionId} x{e.Amount} ({e.Detail}): not offered for {CombatWorld.ClientRefusalBlockSeconds} s" });
                Console.WriteLine($"TIMELINE client-refused {e.InstanceId} {e.AbilityId} action={e.SourceActionId} count={e.Amount} reason={e.Detail} tick={e.Tick}");
                break;
            case "cast-intent-expired":
                Emit(new { type = "intent-expired", source = e.ActorId, actionId = e.SourceActionId, instance = e.InstanceId, reason = e.Detail });
                Console.WriteLine($"TIMELINE intent-expired {e.InstanceId} {e.AbilityId} {e.Detail} tick={e.Tick}");
                break;
            case "cast-confirmed":
                Console.WriteLine($"TIMELINE confirmed {e.Detail} {e.AbilityId} slackTicks={e.Amount} tick={e.Tick}");
                break;
            case "cast-cancelled":
                Emit(new { type = "cancel", source = e.ActorId, actionId = e.SourceActionId, instance = e.InstanceId, reason = e.Detail });
                break;
            case "damage" when e.AbilityId is CombatWorld.AutoAttackId or CombatWorld.AutoShotId:
                // E8 item 3: rules auto-attack (TC Action 7 攻擊 / 8 射擊, MEASURED sheet); the front sends a native Effect from the attacker
                Emit(new { type = "effect", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, instance = e.InstanceId,
                    target = e.TargetId, amount = e.Amount, heal = false, auto = true });
                break;
            case "damage" or "healed":
                // E7: HoT ticks (Kit "healed" with Detail "hot:<status>", no instance) are marked so the front shows floating
                // text instead of replaying the healer's action every tick
                Emit(new { type = "effect", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, instance = e.InstanceId,
                    target = e.TargetId, amount = e.Amount, heal = e.Kind == "healed",
                    tick = e.Kind == "healed" && e.Detail.StartsWith("hot:", StringComparison.Ordinal) ? "hot" : null });
                break;
            case "raised":
                // E7 (RoleRotation healers): the raised actor stands up in the client; the HP is the rules' value after the raise
                Emit(new { type = "raise", id = e.TargetId, source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, hp = e.Amount });
                if (e.TargetId is { } up && shown.TryGetValue(up, out var us)) { us.Dead = false; us.Hp = e.Amount; }
                break;
            case "status-cleansed":
                Emit(new { type = "log", text = $"status-cleansed {e.ActorId} -> {e.TargetId} ({e.AbilityId}) {e.Detail}" });
                break;
            case "gap-closed":
                // E11 (lane-rules merge): additive kind from ActorStatusEffects (Onslaught etc.); Amount = metres closed x100.
                // The new position reaches the client through the normal snapshot movement (ActorMove for allies); only logged here.
                Emit(new { type = "log", text = $"gap-closed {e.ActorId} -> {e.TargetId} ({e.AbilityId}) {e.Amount / 100.0:F2} m" });
                break;
            case "strategy-rule" when e.ActorId != CharacterId:
                // E7: ally rotation decisions (heal.*, tank.*, gauge.*) for the run logs; the player's own are in the rules log
                Emit(new { type = "log", text = $"strategy-rule {e.ActorId} {e.Detail} -> {e.AbilityId} target {e.TargetId}" });
                break;
            case "utility-used":
                // E6: off-GCD actions (Lucid Dreaming, Swiftcast, Rampart, ...) as an instant action of their own actor (no amount)
                Emit(new { type = "effect", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, instance = e.InstanceId,
                    target = e.TargetId ?? e.ActorId, amount = 0, heal = false, utility = true });
                break;
            case "enemy-hit":
                Emit(new { type = "effect", source = e.ActorId, actionId = 7, ability = e.AbilityId, instance = e.InstanceId,
                    target = e.TargetId, amount = e.Amount, heal = false });
                break;
            case "enemy-telegraph":
                Emit(new { type = "cast", source = e.ActorId, actionId = 0, ability = e.AbilityId, target = e.TargetId,
                    castSeconds = e.ResolvesAt is { } rr ? (rr - e.Tick) / (double)CombatWorld.TicksPerSecond : 1.5, instance = e.InstanceId });
                break;
            case "enemy-defeated":
                if (e.TargetId is { } dead && shown.TryGetValue(dead, out var d)) { d.Dead = true; d.DeadAt = tick; d.Hp = 0; }
                Emit(new { type = "death", id = e.TargetId, killer = e.ActorId });
                break;
            case "actor-downed":
                Emit(new { type = "death", id = e.ActorId, killer = e.TargetId });
                break;
        }
    }

    // ------------------------------------------------------------------------------------------------ socket loop
    public void Serve()
    {
        var listener = new TcpListener(IPAddress.Loopback, a.Port);
        listener.Server.ExclusiveAddressUse = true;
        listener.Start();
        var started = DateTime.UtcNow;
        var watch = System.Diagnostics.Stopwatch.StartNew();
        var period = TimeSpan.FromSeconds(1.0 / CombatWorld.TicksPerSecond);
        TcpClient? client = null; NetworkStream? stream = null; var inbuf = new StringBuilder(); var buf = new byte[65536];
        var next = watch.Elapsed;
        try
        {
            while (a.Seconds <= 0 || (DateTime.UtcNow - started).TotalSeconds < a.Seconds)
            {
                if (client is null && listener.Pending())
                {
                    client = listener.AcceptTcpClient(); client.NoDelay = true; stream = client.GetStream();
                    Console.WriteLine("FRONT connected " + client.Client.RemoteEndPoint);
                }
                if (stream is not null)
                {
                    try
                    {
                        while (stream.DataAvailable)
                        {
                            var n = stream.Read(buf, 0, buf.Length);
                            if (n <= 0) throw new IOException("closed");
                            inbuf.Append(Encoding.UTF8.GetString(buf, 0, n));
                        }
                        var text = inbuf.ToString(); var cut = text.LastIndexOf('\n');
                        if (cut >= 0)
                        {
                            inbuf.Clear().Append(text[(cut + 1)..]);
                            foreach (var line in text[..cut].Split('\n', StringSplitOptions.RemoveEmptyEntries))
                            {
                                var m = JsonNode.Parse(line)!.AsObject();
                                if ((string?)m["type"] == "bye") throw new IOException("bye");
                                try { lock (gate) Handle(m); }
                                catch (Exception error) when (error is not IOException) { Console.WriteLine("HANDLE ERROR " + error.Message + " in " + line); }
                            }
                        }
                    }
                    catch (IOException)
                    {
                        Console.WriteLine("FRONT closed"); client!.Dispose(); client = null; stream = null; inbuf.Clear();
                        if (a.Seconds <= 0) break;   // one session per process: the launcher restarts us
                        continue;
                    }
                }
                var now = watch.Elapsed;
                var steps = 0;
                while (now >= next && steps++ < 6) { lock (gate) Tick(); next += period; }
                if (now - next > TimeSpan.FromSeconds(1)) next = now;  // fell behind: do not spiral
                if (stream is not null)
                {
                    var outLines = Drain();
                    if (outLines.Count > 0)
                    {
                        var bytes = Encoding.UTF8.GetBytes(string.Join("\n", outLines) + "\n");
                        try { stream.Write(bytes); } catch (IOException) { }
                    }
                }
                else Drain();
                Thread.Sleep(2);
            }
        }
        finally { listener.Stop(); client?.Dispose(); }
    }

    public void Dispose()
    {
        try { fields?.PersistAll(tick); } catch (Exception) { }
        runs?.Dispose();
    }
}

/// <summary>In-process check (engineering only): load, recruit, engage, see a fight end with events translated.</summary>
public static class SelfTest
{
    /// <summary>E9 item 2 study: run the field for <paramref name="seconds"/> and print who took the monsters' hits, heals per target,
    /// downs, player cast cancels and, once a second, each engaged monster's enmity holder. Engineering output only.</summary>
    private static void Study(Bridge b, Func<Bridge, List<JsonObject>> step, int seconds, List<(string Kind, long Tick, string Id)> timeline)
    {
        var msgs = new List<JsonObject>();
        var holder = new Dictionary<string, int>(StringComparer.Ordinal);
        var engagedSamples = 0;
        var jobs = new Dictionary<string, string>(StringComparer.Ordinal) { [b.CharacterId] = "player" };
        var refusedBefore = timeline.Count;
        int idleRun = 0, longestIdle = 0;
        for (var s = 0; s < seconds; s++)
        {
            var before = msgs.Count;
            for (var i = 0; i < CombatWorld.TicksPerSecond; i++)
                foreach (var m in step(b)) { m["__t"] = s + i / (double)CombatWorld.TicksPerSecond; msgs.Add(m); }
            var intended = msgs.Skip(before).Any(m => (string?)m["type"] == "intent" && (string?)m["source"] == b.CharacterId);
            if (b.StudySnapshot() is not { } snap) continue;
            // stall: seconds in a row with a living engaged monster but no player intent (E9 advisor check of the range-margin band)
            if (!intended && snap.Enemies.Any(e => e.Health > 0 && e.EnmityByActor is { Count: > 0 }))
            {
                idleRun++; longestIdle = Math.Max(longestIdle, idleRun);
                if (idleRun >= 3 && Environment.GetEnvironmentVariable("OF_STUDY_STALLS") == "1")
                {
                    var me = snap.Actors.First(x => x.Id == b.CharacterId);
                    Console.WriteLine($"  STALL t={s}s run {idleRun}s player mp {me.Mana} AF{me.AstralFire} UI{me.UmbralIce} cast {me.Cast?.AbilityId ?? "-"} target {me.TargetId ?? "-"} | " +
                        string.Join("; ", snap.Enemies.Where(e => e.Health > 0 && e.EnmityByActor is { Count: > 0 }).Select(e =>
                            $"{e.Id} hp {e.Health}/{e.MaxHealth} d {Math.Sqrt(Math.Pow(e.Position.X - me.Position.X, 2) + Math.Pow(e.Position.Z - me.Position.Z, 2)):F1}m on " +
                            string.Join(",", snap.Actors.Where(x => x.TargetId == e.Id).Select(x => jobs.GetValueOrDefault(x.Id, x.Id))))));
                }
            }
            else idleRun = 0;
            foreach (var a in snap.Actors) jobs.TryAdd(a.Id, a.JobId);
            foreach (var e in snap.Enemies.Where(e => e.Health > 0 && e.EnmityByActor is { Count: > 0 }))
            {
                engagedSamples++;
                var top = e.EnmityTargetId ?? "-";
                holder[top] = holder.GetValueOrDefault(top) + 1;
                if (s % 15 == 0)
                    Console.WriteLine($"  t={s}s {e.Name} hp {e.Health}/{e.MaxHealth} holder {jobs.GetValueOrDefault(top, top)} enmity " +
                        string.Join(" ", e.EnmityByActor!.OrderByDescending(x => x.Value).Select(x => $"{jobs.GetValueOrDefault(x.Key, x.Key)}={x.Value:F0}")));
            }
        }
        // E10: fights as the acceptance checker defines them (combat on..off, merged over gaps <= 5 s), in seconds of rules time
        {
            var spans = new List<(double A, double B)>(); double? on = null; var tsec = 0.0;
            foreach (var m in msgs)
            {
                if ((string?)m["type"] == "tick") continue;
                if ((string?)m["type"] == "combat") { if ((bool?)m["on"] == true) on ??= m["__t"]?.GetValue<double>() ?? 0; else if (on is { } o) { spans.Add((o, m["__t"]?.GetValue<double>() ?? 0)); on = null; } }
            }
            if (on is { } o2) spans.Add((o2, seconds));
            var merged = new List<(double A, double B)>();
            foreach (var sp in spans) { if (merged.Count > 0 && sp.A - merged[^1].B <= 5) merged[^1] = (merged[^1].A, sp.B); else merged.Add(sp); }
            _ = tsec;
            Console.WriteLine($"STUDY fights {spans.Count}, merged {merged.Count}: [{string.Join(", ", merged.Select(x => $"{x.B - x.A:F0}s@{x.A:F0}-{x.B:F0}"))}] raw [{string.Join(" ", spans.Select(x => $"{x.A:F0}-{x.B:F0}"))}], longest continuous {merged.Select(x => x.B - x.A).DefaultIfEmpty(0).Max():F0}s; " +
                $"roam {msgs.Count(m => (string?)m["type"] == "warp" && (string?)m["reason"] == "roam end")} walks");
        }
        string J(string? id) => id is null ? "-" : jobs.GetValueOrDefault(id, id.StartsWith("m", StringComparison.Ordinal) ? "monster" : id);
        var hits = msgs.Where(m => (string?)m["type"] == "effect" && ((string?)m["source"] ?? "").StartsWith("m", StringComparison.Ordinal) &&
                                   jobs.ContainsKey((string?)m["target"] ?? "")).ToList();
        Console.WriteLine($"STUDY {seconds}s: monster hits by target: " + string.Join(", ", hits.GroupBy(m => J((string?)m["target"]))
            .Select(g => $"{g.Key} {g.Count()} hits {g.Sum(m => (int)m["amount"]!)} dmg")));
        var heals = msgs.Where(m => (string?)m["type"] == "effect" && (bool?)m["heal"] == true).ToList();
        Console.WriteLine("STUDY heals by target: " + string.Join(", ", heals.GroupBy(m => J((string?)m["target"]))
            .Select(g => $"{g.Key} {g.Count()}x {g.Sum(m => (int)m["amount"]!)}")) + " | by source: " +
            string.Join(", ", heals.GroupBy(m => J((string?)m["source"])).Select(g => $"{g.Key} {g.Count()}x")));
        Console.WriteLine("STUDY downs: " + string.Join(", ", msgs.Where(m => (string?)m["type"] == "death" && jobs.ContainsKey((string?)m["id"] ?? ""))
            .GroupBy(m => J((string?)m["id"])).Select(g => $"{g.Key} x{g.Count()}")) +
            $" | raises {msgs.Count(m => (string?)m["type"] == "raise")} | monster deaths {msgs.Count(m => (string?)m["type"] == "death" && ((string?)m["id"] ?? "").StartsWith("m", StringComparison.Ordinal))}");
        Console.WriteLine($"STUDY enmity holder samples ({engagedSamples}): " + string.Join(", ", holder.OrderByDescending(x => x.Value).Select(x => $"{J(x.Key)} {x.Value}")));
        Console.WriteLine("STUDY player cancels: " + string.Join(", ", timeline.Skip(refusedBefore).Where(x => x.Kind == "cancel").Select(x => x.Id)) +
            $" | ally utilities: " + string.Join(", ", msgs.Where(m => (string?)m["type"] == "effect" && (bool?)m["utility"] == true && (string?)m["source"] != b.CharacterId)
                .GroupBy(m => $"{J((string?)m["source"])}:{(int)m["actionId"]!}").Select(g => $"{g.Key} x{g.Count()}")));
        Console.WriteLine("STUDY status ids on allies: " + string.Join(", ", msgs.Where(m => (string?)m["type"] == "status" && (string?)m["id"] != b.CharacterId)
            .SelectMany(m => m["statuses"]!.AsArray().Select(x => $"{J((string?)m["id"])}:{(int)x!["statusId"]!}")).Distinct()));
        if (b.StudySnapshot() is { } end)
        {
            Console.WriteLine("STUDY enemy-removed reasons: " + string.Join(", ", end.Events.Where(e => e.Kind == "enemy-removed").GroupBy(e => e.Detail).Select(g => $"{g.Key} x{g.Count()}")));
            Console.WriteLine("STUDY player cancel reasons: " + string.Join(", ", end.Events.Where(e => e.Kind == "cast-cancelled" && e.ActorId == b.CharacterId)
                .Select(e => $"{e.InstanceId}@{e.Tick}:{e.Detail}")));
            Console.WriteLine("STUDY E10 player retarget/fizzle: " + string.Join(", ", end.Events.Where(e => e.ActorId == b.CharacterId &&
                    e.Kind is "cast-retargeted" or "cast-fizzled" or "confirm-retargeted" or "confirm-fizzled" or "client-refused-target")
                .GroupBy(e => e.Kind).Select(g => $"{g.Key} x{g.Count()}")) +
                $" | rule refusals of requests {timeline.Skip(refusedBefore).Count(x => x.Kind == "refused")}" +
                $" | longest player cast gap in a fight see STUDY player intents line");
            Console.WriteLine("STUDY player rules: " + string.Join(" ", end.Events.Where(e => e.Kind == "strategy-rule" && e.ActorId == b.CharacterId)
                .Take(30).Select(e => $"{e.Detail}:{e.SourceActionId}")));
            Console.WriteLine("STUDY removals near cancels: " + string.Join(", ", end.Events.Where(e => e.Kind == "enemy-removed" &&
                end.Events.Any(c => c.Kind == "cast-cancelled" && c.ActorId == b.CharacterId && c.Tick == e.Tick)).Select(e => $"{e.TargetId}@{e.Tick}:{e.Detail}")));
        }
        Console.WriteLine($"STUDY player intents {msgs.Count(m => (string?)m["type"] == "intent" && (string?)m["source"] == b.CharacterId)}, longest stall with an engaged monster {longestIdle}s, " +
            "client-refused " + msgs.Count(m => (string?)m["type"] == "log" && ((string?)m["text"] ?? "").StartsWith("client-refused", StringComparison.Ordinal)));
        foreach (var l in msgs.Where(m => (string?)m["type"] == "log").Select(m => (string?)m["text"]).Where(t => t is not null && t.Contains("tank.")).Distinct().Take(8))
            Console.WriteLine("  " + l);
    }

    public static int Run(Args a)
    {
        var dir = Path.Combine(Path.GetTempPath(), "of-selftest-" + Guid.NewGuid().ToString("N")[..8]);
        var fails = 0; var checks = 0;
        void Check(bool ok, string what) { checks++; if (!ok) fails++; Console.WriteLine((ok ? "PASS " : "FAIL ") + what); }
        // E8: a simulated client for client-timed casts: every player intent is answered by its own request (confirm) after
        // ClientLagTicks, as the front does when the client's 473 arrives. Records the per-cast timeline for the checks below.
        const int ClientLagTicks = 4;
        long stepTick = 0, clientBusyUntil = 0; var seqN = 100;
        var due = new List<(long At, JsonObject M)>();
        var timeline = new List<(string Kind, long Tick, string Id)>();
        int intentOrderViolations = 0, intentSteps = 0;
        List<JsonObject> Step(Bridge bb)
        {
            stepTick++;
            foreach (var d in due.Where(d => d.At <= stepTick).ToList())
            {
                due.Remove(d); bb.Handle(d.M); timeline.Add(("confirm", stepTick, (string?)d.M["intent"] ?? ""));
            }
            bb.Tick();
            var got = bb.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            var firstIntent = got.FindIndex(m => (string?)m["type"] == "intent");
            if (firstIntent >= 0 && got.Skip(firstIntent).Any(m => (string?)m["type"] is "hp" or "status" or "gauge" or "mp")) intentOrderViolations++;
            if (firstIntent >= 0) intentSteps++;
            foreach (var m in got)
            {
                var t = (string?)m["type"];
                if (t == "confirmed" && (bool?)m["accepted"] == true && (double?)m["castSeconds"] is > 0 and var cs)
                    clientBusyUntil = stepTick + (long)(cs * CombatWorld.TicksPerSecond);
                // E10: the front clears the client's queue slot when the rules expire a queued intent (launch_mem E10_STUB); without the
                // clear (OF_SELFTEST_NO_QUEUE_CLEAR=1) the one-slot client queue still fires it later, as in e9c
                if (t == "intent-expired" && Environment.GetEnvironmentVariable("OF_SELFTEST_NO_QUEUE_CLEAR") != "1")
                    due.RemoveAll(d => (string?)d.M["intent"] == (string?)m["instance"]);
                if (t == "intent" && (string?)m["source"] == bb.CharacterId)
                {
                    timeline.Add(("intent", stepTick, (string?)m["instance"] ?? ""));
                    // E10: the client's one-slot queue keeps an entry through its own running cast, then requests it
                    due.Add((Math.Max(stepTick, clientBusyUntil) + ClientLagTicks, new JsonObject { ["type"] = "confirm", ["seq"] = seqN++, ["actionId"] = (int)m["actionId"]!,
                        ["target"] = (string?)m["target"], ["intent"] = (string?)m["instance"], ["clientT"] = Bridge.Now() }));
                }
                if (t is "cast" or "cancel" && (string?)m["source"] == bb.CharacterId) timeline.Add((t!, stepTick, (string?)m["instance"] ?? ""));
                if (t == "confirmed") timeline.Add(((bool?)m["accepted"] == true ? "confirmed" : "refused", stepTick, (string?)m["instance"] ?? (string?)m["reason"] ?? ""));
            }
            return got;
        }
        using (var b = new Bridge(a with { StateDir = dir, TestCareerLevel = a.TestCareerLevel > 0 ? a.TestCareerLevel : 24 }))
        {
            b.Load();
            b.Handle(new JsonObject { ["type"] = "hello" });
            var out1 = b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            var entered = out1.FirstOrDefault(m => (string?)m["type"] == "entered");
            Check(entered is not null && (int)entered["territory"]! == a.Territory, "entered territory " + entered?.ToJsonString());
            for (var i = 0; i < 60; i++) b.Tick();
            var first = b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            Check(!first.Any(m => (string?)m["type"] == "spawn" && (string?)m["kind"] == "ally"), "no allies before recruit");
            Check(!first.Any(m => (string?)m["type"] == "cast"), "no auto-engage before the front's ready");
            Check(b.FieldHeld && !first.Any(m => (string?)m["type"] is "intent" or "effect" or "move"),
                "E8: the field is held until the client is ready (no intent, effect or monster move while it loads)");
            Check(b.SheetMismatches.Count == 0, "rules base cast/recast equal the TC Action sheet: " + string.Join("; ", b.SheetMismatches));
            Check(b.SheetCastSeconds(142) == 2.0, "Blizzard sheet cast 2.0 s");
            Check(b.SpawnSource().StartsWith(FieldTerritory.DatasetStatRule), "spawns from data/original-client/spawns: " + b.SpawnSource());
            b.Handle(new JsonObject { ["type"] = "ready" });
            // E6: a solo stretch first (the player alone lands its own Blizzards: element state -> gauge), then recruit
            var solo = new List<JsonObject>();
            var soloSeconds = int.TryParse(Environment.GetEnvironmentVariable("OF_SELFTEST_SOLO_SECONDS"), out var ss) ? ss : 15;   // E8: longer solo study runs
            for (var i = 0; i < 60 * soloSeconds; i++) solo.AddRange(Step(b));
            Check(solo.Any(m => (string?)m["type"] == "effect" && (string?)m["source"] == b.CharacterId && (int?)m["amount"] > 0), "solo: the player's own Blizzard lands");
            Check(solo.Any(m => (string?)m["type"] == "gauge" && (int)m["umbralIce"]! > 0), "solo: job gauge message carries the rules' Umbral Ice: " +
                string.Join(" ", solo.Where(m => (string?)m["type"] == "gauge").Take(6).Select(m => $"AF{m["astralFire"]}/UI{m["umbralIce"]}")));
            if (a.ClientTimed)
            {
                // E8 item 1: every player cast starts at the client's request; nothing is cancelled while the player fights alone
                var confirmed = timeline.Where(x => x.Kind == "confirmed").Select(x => x.Id).ToHashSet();
                var casts = timeline.Where(x => x.Kind == "cast").ToList();
                Console.WriteLine($"  client-timed solo: intents {timeline.Count(x => x.Kind == "intent")}, confirms {timeline.Count(x => x.Kind == "confirm")}, " +
                    $"accepted {confirmed.Count}, refused {timeline.Count(x => x.Kind == "refused")}, casts {casts.Count}, cancels {timeline.Count(x => x.Kind == "cancel")}");
                Check(confirmed.Count > 3 && timeline.Count(x => x.Kind == "refused") == 0, "client-timed: the player's intents are confirmed by the client's requests");
                Check(casts.All(c => confirmed.Contains(c.Id)), "client-timed: every player cast message belongs to a confirmed request (no cast before the client's)");
                Check(timeline.Count(x => x.Kind == "cancel") == 0, "client-timed: no player cast cancelled while fighting alone");
                var inst = timeline.Where(x => x.Kind == "confirmed").Select(x => x.Id).ToList();
                Check(intentSteps > 0 && intentOrderViolations == 0, $"E9: intents are sent after the same tick's HP/MP, gauge and status messages ({intentSteps} ticks with intents)");
                Check(inst.Count == inst.Distinct().Count(), "client-timed: every accepted confirm names its own new instance (e8a: an oGCD confirmed mid-cast returned the cast's id)");
            }
            if (int.TryParse(Environment.GetEnvironmentVariable("OF_STUDY_SECONDS"), out var studySeconds) && studySeconds > 0)
            {
                // E9 item 2 study (engineering only, not a check): who the monsters hit, who heals whom, who holds enmity
                if (Environment.GetEnvironmentVariable("OF_STUDY_SOLO") != "1") b.Handle(new JsonObject { ["type"] = "command", ["name"] = "recruit" });
                Study(b, Step, studySeconds, timeline);
                try { Directory.Delete(dir, true); } catch (IOException) { }
                return 0;
            }
            b.Handle(new JsonObject { ["type"] = "command", ["name"] = "recruit" });
            var all = new List<JsonObject>();
            for (var i = 0; i < 60 * 40; i++) all.AddRange(Step(b));
            all.AddRange(first);
            int Count(string t) => all.Count(m => (string?)m["type"] == t);
            Check(all.Count(m => (string?)m["type"] == "spawn" && (string?)m["kind"] == "ally") >= 2, "allies spawned after recruit: " +
                all.Count(m => (string?)m["type"] == "spawn" && (string?)m["kind"] == "ally"));
            // E8: the field is held until ready, so the monsters' first spawn messages come in the solo stretch
            Check(solo.Concat(all).Any(m => (string?)m["type"] == "spawn" && (string?)m["kind"] == "enemy"), "monsters spawned: " +
                solo.Concat(all).Count(m => (string?)m["type"] == "spawn" && (string?)m["kind"] == "enemy"));
            Check(all.Any(m => (string?)m["type"] == "party"), "party message");
            // E7 (RoleRotation events): HoT ticks are marked, raise becomes its own message, ally strategy rules are logged
            b.Drain();
            b.TranslateForTest(new CombatEvent(0, 0, "healed", "ally-h", "ally-t", "cnj.regen", 40, 137, null, "hot:cnj.regen"));
            b.TranslateForTest(new CombatEvent(0, 0, "healed", "ally-h", "ally-t", "cnj.cure", 300, 120, "cure-1"));
            b.TranslateForTest(new CombatEvent(0, 0, "raised", "ally-h", "ally-t", "cnj.raise", 150, 125, "raise-1"));
            b.TranslateForTest(new CombatEvent(0, 0, "strategy-rule", "ally-h", "ally-t", "cnj.raise", 0, 125, null, "heal.raise"));
            var ev = b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            Check(ev.Count == 4 && (string?)ev[0]["tick"] == "hot" && (bool)ev[0]["heal"]! && ev[1]["tick"] is null &&
                  (string?)ev[2]["type"] == "raise" && (string?)ev[2]["id"] == "ally-t" && (int)ev[2]["hp"]! == 150 &&
                  (string?)ev[3]["type"] == "log" && ((string?)ev[3]["text"])!.Contains("heal.raise"),
                "E7 HoT tick marked, raise message, ally strategy-rule logged: " + string.Join(" ", ev.Select(m => m.ToJsonString())));
            // E11: the lane's additive `gap-closed` kind is accepted (one log line, no exception, nothing else emitted)
            b.TranslateForTest(new CombatEvent(0, 0, "gap-closed", "ally-t", "m1", "war.onslaught", 1250, 7386, null));
            var gap = b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            Check(gap.Count == 1 && (string?)gap[0]["type"] == "log" && ((string?)gap[0]["text"])!.Contains("12.50 m"),
                "E11 gap-closed event tolerated and logged: " + string.Join(" ", gap.Select(m => m.ToJsonString())));
            foreach (var g in all.Where(m => (string?)m["type"] == "despawn").GroupBy(m => (string?)m["id"]).OrderByDescending(g => g.Count()).Take(3))
                Console.WriteLine($"  despawn {g.Key} x{g.Count()}");
            Check(all.Where(m => (string?)m["type"] == "despawn").GroupBy(m => (string?)m["id"]).All(g => g.Count() <= 3), "no spawn/despawn flapping");
            Console.WriteLine($"counts: cast={Count("cast")} effect={Count("effect")} hp={Count("hp")} move={Count("move")} death={Count("death")} despawn={Count("despawn")} log={Count("log")}");
            foreach (var m in all.Where(m => (string?)m["type"] is "log").Take(10)) Console.WriteLine("  " + m.ToJsonString());
            Check(Count("cast") > 0 && all.Any(m => (string?)m["type"] == "cast" && (string?)m["source"] == b.CharacterId), "player auto-cast from the rules");
            Check(Count("effect") > 0, "effects");
            var moveRate = all.Where(m => (string?)m["type"] == "move").GroupBy(m => (string?)m["id"]).Select(g => g.Count()).DefaultIfEmpty(0).Max();
            Check(moveRate <= 40 * 5 + 1, $"ActorMove <= 5 Hz per actor (max {moveRate} in 40 s)");
            Check(all.Any(m => (string?)m["type"] == "level"), "career EXP/level message after kills");
            Check(Count("death") > 0, "a monster died");
            var deadIds = all.Where(m => (string?)m["type"] == "death").Select(m => (string?)m["id"]).ToHashSet();
            Check(all.Any(m => (string?)m["type"] == "despawn" && deadIds.Contains((string?)m["id"])), "dead monster despawned later");
            foreach (var m in all.Where(m => (string?)m["type"] is "cast" or "effect" or "death").Take(12)) Console.WriteLine("  " + m.ToJsonString());
            foreach (var g in all.Where(m => (string?)m["type"] is "cast" or "effect").GroupBy(m => ((string?)m["source"] ?? "") + " " + (string?)m["type"]))
                Console.WriteLine($"  by source {g.Key} x{g.Count()} actions [{string.Join(",", g.Select(m => (int?)m["actionId"] ?? 0).Distinct())}]");
            var allySpawns = all.Where(m => (string?)m["type"] == "spawn" && (string?)m["kind"] == "ally").ToList();
            foreach (var s in allySpawns)
            {
                var lastMove = all.LastOrDefault(m => (string?)m["type"] == "move" && (string?)m["id"] == (string?)s["id"]) ?? s;
                Console.WriteLine($"  ally {s["name"]} {s["jobId"]} moves {all.Count(m => (string?)m["type"] == "move" && (string?)m["id"] == (string?)s["id"])} last ({(double)lastMove["x"]!:F1},{(double)lastMove["z"]!:F1}) mp msgs {all.Count(m => (string?)m["type"] == "hp" && (string?)m["id"] == (string?)s["id"])}");
            }
            Check(allySpawns.All(s => all.Any(m => (string?)m["type"] == "effect" && (string?)m["source"] == (string?)s["id"] && !(bool)m["heal"]! && (int)m["amount"]! > 0)
                || all.Any(m => (string?)m["type"] == "effect" && (string?)m["source"] == (string?)s["id"] && (bool)m["heal"]!)),
                "every ally produces its own damage or heal effects");
            Console.WriteLine("  rules player: " + b.DebugPlayer() + " | " + b.DebugActors());
            Check(allySpawns.All(s => (int?)s["mpMax"] > 0), "ally MP and max MP from the rules in the spawn (hp messages carry later changes)");
            if (a.LevelHp && Bridge.LoadLevelHealth(a.ProjectRoot) is { } lh)
            {
                // E8 item 2: ally max HP from data/original-client/level-health.json (floor 1000 + gear)
                var hp = allySpawns.Select(s => ((string)s["jobId"]!, (int)s["level"]!, (int)s["hpMax"]!)).ToList();
                Check(hp.Count > 0 && hp.All(x => x.Item3 >= lh(x.Item1, x.Item2)) && hp.Any(x => x.Item3 == lh(x.Item1, x.Item2)),
                    "E8 ally max HP from level-health.json: " + string.Join(", ", hp.Select(x => $"{x.Item1} Lv{x.Item2} {x.Item3} (table {lh(x.Item1, x.Item2)})")));
            }
            if (a.AutoAttacks)
                Check(all.Any(m => (string?)m["type"] == "effect" && (bool?)m["auto"] == true && (int?)m["actionId"] is 7 or 8 &&
                          allySpawns.Any(s => (string?)s["id"] == (string?)m["source"])),
                    "E8 a physical ally auto-attacks (effect auto=true, TC action 7/8): " +
                    all.Count(m => (string?)m["type"] == "effect" && (bool?)m["auto"] == true) + " swings");
            {
                // E7: native status icons: status lists come from the rules (ids are TC Status rows) and change over the fight
                var st = solo.Concat(all).Where(m => (string?)m["type"] == "status").ToList();
                var ids = st.SelectMany(m => m["statuses"]!.AsArray().Select(x => (int)x!["statusId"]!)).Distinct().OrderBy(x => x).ToList();
                Console.WriteLine($"  status messages {st.Count}; ids [{string.Join(",", ids)}]; e.g. " + string.Join(" | ", st.Where(m => m["statuses"]!.AsArray().Count > 0).Take(3).Select(m => m.ToJsonString())));
                Check(st.Count > 0 && ids.All(x => x > 0), "status lists emitted with TC Status ids");
                Check(st.Any(m => (string?)m["id"] == b.CharacterId && m["statuses"]!.AsArray().Any(x => (int)x!["statusId"]! == Bridge.ThunderheadStatus))
                      || !solo.Concat(all).Any(m => (string?)m["type"] == "cast" && (int?)m["actionId"] == 144),
                      "Thunderhead 3870 is shown on the player whenever the rules hold it (needed by the client for Thunder)");
                Check(b.Log.Any(l => l.StartsWith("start-near-monster: character Lv", StringComparison.Ordinal)), "start spot chosen by the character's level: " +
                      b.Log.FirstOrDefault(l => l.StartsWith("start-near-monster", StringComparison.Ordinal)));
            }
            {
                // E6: at every ally hit, where the allies stand (last sent positions): never stacked on each other.
                // E8 (flake, E7: 1 failure in 5 at median 1.5 m): the self-test drew a new session seed every run (FieldWorld nonce:
                // wander, crits, enemy picks, hence which hits fall while allies walk). It now replays one fixed seed (SelfTestNonce;
                // 30 seeds checked 2026-12-06, medians 1.7-5.8 m, all pass); the E6 criterion is unchanged.
                var at = new Dictionary<string, (double X, double Z)>();
                var closest = double.MaxValue; var samples = 0; var pairs = new List<double>();
                foreach (var m in all)
                {
                    var t = (string?)m["type"];
                    if (t is "spawn" or "move" && m["x"] is not null && m["id"] is { } mid) at[(string)mid!] = ((double)m["x"]!, (double)m["z"]!);
                    if (t == "effect" && allySpawns.Any(s => (string?)s["id"] == (string?)m["source"]))
                    {
                        var ps = allySpawns.Where(s => at.ContainsKey((string)s["id"]!)).Select(s => at[(string)s["id"]!]).ToList();
                        if (ps.Count < 2) continue;
                        var here = double.MaxValue;
                        for (var i = 0; i < ps.Count; i++) for (var j = i + 1; j < ps.Count; j++)
                            here = Math.Min(here, Math.Sqrt(Math.Pow(ps[i].X - ps[j].X, 2) + Math.Pow(ps[i].Z - ps[j].Z, 2)));
                        pairs.Add(here); closest = Math.Min(closest, here);
                        samples++;
                    }
                }
                Console.WriteLine("  closest ally pair at each ally hit (m): " + string.Join(" ", pairs.Select(d => d.ToString("F1"))) +
                    $" | under 1 m: {pairs.Count(d => d < 1)}/{pairs.Count}");
                // the first hits can come while the allies are still walking out of the follow formation
                var median = pairs.OrderBy(d => d).ElementAtOrDefault(pairs.Count / 2);
                Check(samples > 0 && median > 1.5, $"allies fight from separate positions (median closest pair {median:F1} m over {samples} ally hits; min {closest:F1} m)");
            }
            Console.WriteLine("  player hits landed: " + all.Count(m => (string?)m["type"] == "effect" && (string?)m["source"] == b.CharacterId && (int?)m["amount"] > 0));
            foreach (var m in all.Where(m => (string?)m["type"] == "effect" && (bool?)m["utility"] == true).Take(4)) Console.WriteLine("  utility " + m.ToJsonString());
            b.Handle(new JsonObject { ["type"] = "command", ["name"] = "disband" });
            var gone = new List<JsonObject>();
            for (var i = 0; i < 60 * 6; i++) gone.AddRange(Step(b));
            var allyIds = all.Where(m => (string?)m["type"] == "spawn" && (string?)m["kind"] == "ally").Select(m => (string?)m["id"]).ToHashSet();
            Check(allyIds.All(id => gone.Any(m => (string?)m["type"] == "despawn" && (string?)m["id"] == id)), "allies despawned after disband");
            b.Handle(new JsonObject { ["type"] = "command", ["name"] = "auto off" });
            var sawAutoOff = b.Drain().Any(l => l.Contains("\"auto\":false"));
            Check(sawAutoOff, "auto off acknowledged");
            b.Handle(new JsonObject { ["type"] = "request", ["seq"] = 7, ["actionId"] = 142, ["target"] = null });
            var res = b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).FirstOrDefault(m => (string?)m["type"] == "result");
            Check(res is not null && (int)res["seq"]! == 7, "manual request answered: " + res?.ToJsonString());
        }
        try { Directory.Delete(dir, true); } catch (IOException) { }
        Console.WriteLine($"SELFTEST {checks - fails}/{checks}");
        return fails == 0 ? 0 : 1;
    }
}
