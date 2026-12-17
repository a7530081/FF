using System.Diagnostics;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Security.Cryptography;

var project = FindProject();
// E19 offline pacing measurement (PacingChecks.Measure): `pacing [outDir] [--write-table]`; nothing else runs.
if (args.FirstOrDefault() == "pacing")
    return PacingChecks.Measure(project, args.Length > 1 && !args[1].StartsWith("--", StringComparison.Ordinal) ? Path.GetFullPath(args[1])
        : Path.Combine(project, "work/e19/pacing"), args.Contains("--write-table"));
// E22 offline pacing matrix (PacingChecks.Matrix): `matrix [outDir]`; nothing else runs.
if (args.FirstOrDefault() == "matrix")
    return PacingChecks.Matrix(project, args.Length > 1 ? Path.GetFullPath(args[1]) : Path.Combine(project, "work/e22/pacing"));
// The project used to live under <workspace>/outputs/FFXIVReimagined; it now also runs as its own workspace root.
var workspace = File.Exists(Path.Combine(project, "work/engine_route/dotnet/dotnet.exe")) ? project
    : Directory.GetParent(Directory.GetParent(project)!.FullName)!.FullName;
// The selective runner supplies its existing per-run directory. Never accept
// an arbitrary destination or change the input project for isolated checks.
var suiteOutput = Environment.GetEnvironmentVariable("REIMAGINED_SUITE_OUTPUT");
if (suiteOutput != null)
{
    var results = Path.Combine(project, "work/e27/suite/results");
    if (!Path.IsPathFullyQualified(suiteOutput) ||
        !System.Text.RegularExpressions.Regex.IsMatch(Path.GetRelativePath(results, suiteOutput),
            @"\A[0-9]{8}-[0-9]{6}-impacted-[a-f0-9]{8}\z") ||
        !Directory.Exists(suiteOutput) || File.GetAttributes(suiteOutput).HasFlag(FileAttributes.ReparsePoint))
    {
        Console.Error.WriteLine("Expected an existing isolated suite result directory.");
        return 2;
    }
}
if (suiteOutput != null && Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY") != "1")
{
    Console.Error.WriteLine("Isolated checks must run in process.");
    return 2;
}
var data = suiteOutput == null
    ? Path.Combine(project, "state/server-checks", Guid.NewGuid().ToString("N"))
    : Path.Combine(suiteOutput, "tmp/server-checks", Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(data);
var dotnet = Path.Combine(workspace, "work/engine_route/dotnet/dotnet.exe");
var serverDll = Environment.GetEnvironmentVariable("FFXIV_SERVER_TEST_DLL") ??
    Path.Combine(project, "src/Reimagined.Server/bin/Release/net8.0/Reimagined.Server.dll");
var url = "http://127.0.0.1:" + (Environment.GetEnvironmentVariable("FFXIV_SERVER_TEST_PORT") ?? "17449");
var observations = new List<object>();
var log = new StringBuilder();
var failed = 0;
var watch = Stopwatch.StartNew();
// Schedule only the five independent offline checks. Each has a distinct synthetic store.
// Consume results below in the same order and with the same error handling as the serial run.
bool Flag(string key) => Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_" + key) == "1";
var parallelChecks = Flag("PARALLEL") && Flag("IN_PROCESS_ONLY") && Flag("SKIP_STORY")
    && !Flag("ONLY_TERRITORY") && !Flag("ONLY_PACING") && !Flag("ONLY_STORY");
Func<Task<List<object>>> Schedule(string name, Func<string, string, Task<List<object>>> run)
{
    async Task<List<object>> Measure()
    {
        var elapsed = Stopwatch.StartNew();
        try { return await run(project, Path.Combine(data, name)); }
        finally { Console.WriteLine($"server timing {name} {elapsed.ElapsedMilliseconds} ms"); }
    }
    if (!parallelChecks) return Measure;
    var started = Task.Run(Measure);
    return () => started;
}
var checkTerritory = Schedule("territory", TerritoryChecks.RunAsync);
var checkTown = Schedule("town", TownChecks.RunAsync);
var checkField = Schedule("field", FieldChecks.RunAsync);
var checkPacing = Schedule("pacing", PacingChecks.RunAsync);
var checkLimitBreak = Schedule("limit", LimitBreakChecks.RunAsync);
// In-process data-driven territory serving and travel checks (served index, exit walk, teleport, airship warp, settle).
if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_STORY") != "1" && Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_PACING") != "1")
try
{
    foreach (var result in await checkTerritory())
    {
        observations.Add(result);
        if (result.GetType().GetProperty("passed")?.GetValue(result) is false) failed++;
    }
}
catch (Exception error) { failed++; observations.Add(new { name = "territory_in_process_setup", passed = false, error = error.ToString() }); }
if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_TERRITORY") == "1")
{
    File.WriteAllText(Path.Combine(data, "territory-checks.json"), JsonSerializer.Serialize(observations, new JsonSerializerOptions { WriteIndented = true }));
    Console.WriteLine($"territory only: {failed} failed ({data})");
    return failed == 0 ? 0 : 1;
}
// In-process town territory checks (no HTTP; temporary save under the checks data directory).

if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_STORY") != "1" && Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_PACING") != "1")
try
{
    foreach (var result in await checkTown())
    {
        observations.Add(result);
        if (result.GetType().GetProperty("passed")?.GetValue(result) is false) failed++;
    }
}
catch (Exception error) { failed++; observations.Add(new { name = "town_territory_in_process_setup", passed = false, error = error.ToString() }); }
// In-process open-field checks (Western Thanalan 140; manual ticks, temporary save under the checks data directory).

if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_STORY") != "1" && Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_PACING") != "1")
try
{
    foreach (var result in await checkField())
    {
        observations.Add(result);
        if (result.GetType().GetProperty("passed")?.GetValue(result) is false) failed++;
    }
}
catch (Exception error) { failed++; observations.Add(new { name = "field_world_in_process_setup", passed = false, error = error.ToString() }); }
// E19 combat pacing (original-front-monster-hp-v2): Lv5/Lv10 THM, CNJ, GLA solo kills of a 140 dataset placement in 10-20 s.
if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_STORY") != "1")
try
{
    foreach (var result in await checkPacing())
    {
        observations.Add(result);
        if (result.GetType().GetProperty("passed")?.GetValue(result) is false) failed++;
    }
}
catch (Exception error) { failed++; observations.Add(new { name = "field_pacing_in_process_setup", passed = false, error = error.ToString() }); }
if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_ONLY_PACING") == "1")
{
    File.WriteAllText(Path.Combine(data, "pacing-only-checks.json"), JsonSerializer.Serialize(observations, new JsonSerializerOptions { WriteIndented = true }));
    Console.WriteLine($"pacing only: {failed} failed ({data})");
    return failed == 0 ? 0 : 1;
}
// In-process main scenario step runtime (data/story/msq on the real town/field geometry; temporary save).
if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_SKIP_STORY") != "1")
try
{
    foreach (var result in await StoryChecks.RunAsync(project, Path.Combine(data, "story")))
    {
        observations.Add(result);
        if (result.GetType().GetProperty("passed")?.GetValue(result) is false) failed++;
    }
}
catch (Exception error) { failed++; observations.Add(new { name = "story_in_process_setup", passed = false, error = error.ToString() }); }
foreach (var result in await checkLimitBreak()) { observations.Add(result); if (result.GetType().GetProperty("passed")?.GetValue(result) is false) failed++; }
if (Environment.GetEnvironmentVariable("FFXIV_SERVER_CHECKS_IN_PROCESS_ONLY") == "1")
{
    Directory.CreateDirectory(data);
    File.WriteAllText(Path.Combine(data, "in-process-checks.json"), JsonSerializer.Serialize(observations, new JsonSerializerOptions { WriteIndented = true }));
    Console.WriteLine($"in-process only: {failed} failed, {observations.Count(o => o.GetType().GetProperty("skipped") is not null)} skipped ({data})");
    return failed == 0 ? 0 : 1;
}
// Seamless open field over its own host (separate data directory): a fresh Ul'dah THM walks out of town server-side.
var process = StartServer(Path.Combine(data, "field-http"));
try
{
    await WaitForHealth();
    using var fieldClient = await OpenClient();
    var fieldToken = fieldClient.DefaultRequestHeaders.Authorization!.Parameter;
    var fieldCharacter = (await Post(fieldClient, "/api/characters", new { requestId = "create-field", name = "野外通訊", jobId = "THM" }))
        .GetProperty("career").GetProperty("characterId").GetString()!;
    // Seamless open field over HTTP: enter 140, walk server-side, target a monster and fight it in place, restart, leave.
    var fieldEntered = await Command(fieldClient, fieldCharacter, "field-world-enter", "territory-enter", new { territoryId = 140 });
    True(fieldEntered.GetProperty("accepted").GetBoolean());
    var fieldState = await State(fieldClient, fieldCharacter);
    Equal("field", fieldState.GetProperty("location").GetString());
    var fieldWorld = fieldState.GetProperty("world");
    Equal(140, fieldWorld.GetProperty("territoryId").GetInt32());
    True(fieldWorld.GetProperty("companions").GetArrayLength() == 3);
    double Px(JsonElement e) => e.GetProperty("x").GetDouble();
    double Pz(JsonElement e) => e.GetProperty("z").GetDouble();
    // state.mode is "field"; the client loading hold drops a carried move and refuses fighting until territory-ready.
    Equal("field", fieldState.GetProperty("mode").GetString());
    var arrivalSelf = fieldWorld.GetProperty("self");
    True(arrivalSelf.GetProperty("loading").GetBoolean());
    var carried = await Command(fieldClient, fieldCharacter, "field-carried-move", "territory-move", new { x = -1, z = 0 });
    Equal("loading", carried.GetProperty("result").GetProperty("status").GetString());
    var loadingTarget = await Rejected(fieldClient, "field-target-while-loading", "territory-target", new { targetId = "m140.none" });
    True(loadingTarget.Contains("field-loading", StringComparison.Ordinal));
    await Task.Delay(500);
    var heldSelf = (await State(fieldClient, fieldCharacter)).GetProperty("world").GetProperty("self");
    True(Math.Abs(Px(heldSelf) - Px(arrivalSelf)) < 0.01 && Math.Abs(Pz(heldSelf) - Pz(arrivalSelf)) < 0.01);
    True((await Command(fieldClient, fieldCharacter, "field-ready", "territory-ready", new { })).GetProperty("accepted").GetBoolean());
    True(!(await State(fieldClient, fieldCharacter)).GetProperty("world").GetProperty("self").GetProperty("loading").GetBoolean());
    observations.Add(new { name = "field_loading_hold_drops_a_carried_move_until_territory_ready_and_state_mode_is_field", passed = true, loadingTarget });
    JsonElement fieldTarget = default;
    var fieldWalk = Stopwatch.StartNew();
    while (fieldWalk.Elapsed < TimeSpan.FromSeconds(40))
    {
        fieldWorld = (await State(fieldClient, fieldCharacter)).GetProperty("world");
        var self = fieldWorld.GetProperty("self");
        var candidates = fieldWorld.GetProperty("monsters").EnumerateArray().Where(m => m.GetProperty("state").GetString() is "idle" or "roaming")
            .OrderBy(m => Math.Pow(Px(m) - Px(self), 2) + Math.Pow(Pz(m) - Pz(self), 2)).ToArray();
        True(candidates.Length > 0);
        fieldTarget = candidates[0];
        var dx = Px(fieldTarget) - Px(self); var dz = Pz(fieldTarget) - Pz(self); var distance = Math.Sqrt(dx * dx + dz * dz);
        if (distance < 20) break;
        await Command(fieldClient, fieldCharacter, "field-walk-" + fieldWorld.GetProperty("serverTick").GetInt64(), "territory-move", new { x = dx / distance, z = dz / distance });
        await Task.Delay(200);
    }
    var fieldTargetId = fieldTarget.GetProperty("id").GetString()!;
    await Command(fieldClient, fieldCharacter, "field-walk-halt", "territory-move", new { x = 0, z = 0 });
    await Task.Delay(300);
    var engagedReply = await Command(fieldClient, fieldCharacter, "field-target", "territory-target", new { targetId = fieldTargetId });
    True(engagedReply.GetProperty("accepted").GetBoolean());
    var beforeFight = (await State(fieldClient, fieldCharacter)).GetProperty("world");
    True(beforeFight.GetProperty("inCombat").GetBoolean());
    var fightStart = beforeFight.GetProperty("self");
    JsonElement fieldKill = default;
    var fightLimit = Stopwatch.StartNew();
    while (fightLimit.Elapsed < TimeSpan.FromSeconds(90))
    {
        var w = (await State(fieldClient, fieldCharacter)).GetProperty("world");
        var kill = w.GetProperty("recentKills").EnumerateArray().Where(k => k.GetProperty("monsterId").GetString() == fieldTargetId).ToArray();
        if (kill.Length > 0 && !w.GetProperty("inCombat").GetBoolean()) { fieldKill = kill[0]; fieldWorld = w; break; }
        await Task.Delay(250);
    }
    True(fieldKill.ValueKind == JsonValueKind.Object);
    Equal(140, fieldKill.GetProperty("territoryId").GetInt32());
    Equal(fieldTarget.GetProperty("bNpcNameId").GetInt32(), fieldKill.GetProperty("bNpcNameId").GetInt32());
    var fightEnd = fieldWorld.GetProperty("self");
    var drift = Math.Sqrt(Math.Pow(Px(fightEnd) - Px(fightStart), 2) + Math.Pow(Pz(fightEnd) - Pz(fightStart), 2));
    if (drift >= 0.5) throw new Exception($"The player moved {drift:F2} m during the fight (no hand-off or snapping expected).");
    observations.Add(new { name = "field_world_http_enter_walk_target_and_kill_in_place", passed = true, monster = fieldTargetId,
        bNpcNameId = fieldKill.GetProperty("bNpcNameId").GetInt32(), monsterName = fieldKill.GetProperty("name").GetString(),
        snapshotBytes = (await Get(fieldClient, "/api/state?characterId=" + fieldCharacter)).GetRawText().Length });
    await Command(fieldClient, fieldCharacter, "field-walk-after", "territory-move", new { x = 1, z = 0 });
    await Task.Delay(700);
    await Command(fieldClient, fieldCharacter, "field-walk-stop", "territory-move", new { x = 0, z = 0 });
    await Task.Delay(1500); // stop is saved at once; the deferred writer flushes shortly after (same wait as the town check)
    var fieldStopped = (await State(fieldClient, fieldCharacter)).GetProperty("world").GetProperty("self");
    var fieldRunId = (await State(fieldClient, fieldCharacter)).GetProperty("character").GetProperty("run").GetProperty("id").GetString();
    process.Kill(entireProcessTree: true);
    await process.WaitForExitAsync();
    process.Dispose();
    process = StartServer(Path.Combine(data, "field-http"));
    await WaitForHealth();
    using var fieldRejoined = await OpenClient(fieldToken);
    var fieldResumed = await State(fieldRejoined, fieldCharacter);
    Equal("field", fieldResumed.GetProperty("location").GetString());
    Equal(fieldRunId, fieldResumed.GetProperty("character").GetProperty("run").GetProperty("id").GetString());
    var fieldResumedSelf = fieldResumed.GetProperty("world").GetProperty("self");
    True(Math.Abs(Px(fieldResumedSelf) - Px(fieldStopped)) < 0.05 && Math.Abs(Pz(fieldResumedSelf) - Pz(fieldStopped)) < 0.05);
    observations.Add(new { name = "field_world_position_and_run_survive_a_hard_killed_server_restart", passed = true });
    async Task<string> Rejected(HttpClient client, string requestId, string kind, object args)
    {
        try { var reply = await Command(client, fieldCharacter, requestId, kind, args); return reply.GetProperty("accepted").GetBoolean() ? "" : reply.GetProperty("reason").GetString() ?? "?"; }
        catch (Exception error) { return error.Message; }
    }
    // Main scenario contract over HTTP (state.quests): the first quest is offered at its issuer; accepting far away is refused.
    var questState = (await State(fieldRejoined, fieldCharacter)).GetProperty("quests");
    Equal("msq-step-runtime-v1", questState.GetProperty("rule").GetString());
    True(questState.GetProperty("available").EnumerateArray().Any(a => a.GetProperty("id").GetInt32() == 66130));
    Equal("維蒙德", questState.GetProperty("guide").GetProperty("targetName").GetString());
    var farAccept = await Rejected(fieldRejoined, "story-accept-far", "story-accept", new { questId = 66130 });
    True(farAccept.Contains("story-issuer-not-in-reach", StringComparison.Ordinal));
    var dialogueReply = await Command(fieldRejoined, fieldCharacter, "story-dialogue-66130", "story-dialogue", new { questId = 66130 });
    True(dialogueReply.GetProperty("result").GetProperty("dialogue").GetArrayLength() > 0);
    observations.Add(new { name = "story_state_quests_contract_over_http", passed = true, farAccept,
        guide = questState.GetProperty("guide").GetProperty("type").GetString() });
    // Automatic skill choices: default on, exposed in the career, toggled by command.
    True((await State(fieldRejoined, fieldCharacter)).GetProperty("character").GetProperty("career").GetProperty("autoPickEnabled").GetBoolean());
    await Command(fieldRejoined, fieldCharacter, "auto-pick-off", "auto-pick", new { enabled = false });
    True(!(await State(fieldRejoined, fieldCharacter)).GetProperty("character").GetProperty("career").GetProperty("autoPickEnabled").GetBoolean());
    await Command(fieldRejoined, fieldCharacter, "auto-pick-on", "auto-pick", new { enabled = true });
    True((await State(fieldRejoined, fieldCharacter)).GetProperty("character").GetProperty("career").GetProperty("autoPickEnabled").GetBoolean());
    observations.Add(new { name = "auto_pick_default_on_and_toggle_over_http", passed = true });
    // Field attunement uses the field-world position (ARR 140 has no positioned ground currents: always refused here).
    var attune = await Rejected(fieldRejoined, "field-attune-in-field", "field-attune", new { currentId = 1 });
    True(attune.Length > 0);
    observations.Add(new { name = "field_attune_reads_the_field_world_position", passed = true, refusal = attune[..Math.Min(attune.Length, 200)] });
    // A horde started from inside the field world: the visit ends, the instanced horde runs, settling resumes the field position.
    var beforeHorde = (await State(fieldRejoined, fieldCharacter)).GetProperty("world").GetProperty("self");
    var horde = await Command(fieldRejoined, fieldCharacter, "field-horde-from-field", "field-horde", new { buildId = "thm.foundation" });
    True(horde.GetProperty("accepted").GetBoolean());
    var hordeState = await State(fieldRejoined, fieldCharacter);
    var hordeLocation = hordeState.GetProperty("location").GetString();
    True(hordeLocation != "field");
    var hordeRun = hordeState.GetProperty("character").GetProperty("run");
    True(hordeRun.GetProperty("dungeonId").GetString()!.StartsWith("field-horde.", StringComparison.Ordinal));
    var hordeLimit = Stopwatch.StartNew(); string? hordePhase = null;
    while (hordeLimit.Elapsed < TimeSpan.FromSeconds(300))
    {
        var run = (await State(fieldRejoined, fieldCharacter)).GetProperty("character").GetProperty("run");
        hordePhase = run.GetProperty("phase").GetString();
        if (hordePhase is "completed" or "failed") break;
        if (run.TryGetProperty("offers", out var offers) && offers.ValueKind == JsonValueKind.Object)
            await Command(fieldRejoined, fieldCharacter, "horde-resolve-" + run.GetProperty("choiceNumber").GetInt32(), "resolve-choices", new { });
        await Task.Delay(500);
    }
    True(hordePhase is "completed" or "failed");
    await Command(fieldRejoined, fieldCharacter, "horde-settle", "settle", new { runId = hordeRun.GetProperty("id").GetString() });
    var afterHorde = await State(fieldRejoined, fieldCharacter);
    Equal("field", afterHorde.GetProperty("location").GetString());
    var resumedSelf = afterHorde.GetProperty("world").GetProperty("self");
    Equal(140, afterHorde.GetProperty("world").GetProperty("territoryId").GetInt32());
    True(Math.Abs(Px(resumedSelf) - Px(beforeHorde)) < 0.5 && Math.Abs(Pz(resumedSelf) - Pz(beforeHorde)) < 0.5);
    observations.Add(new { name = "field_horde_started_inside_the_field_world_settles_back_to_the_field_position", passed = true,
        hordeLocation, hordePhase, seconds = Math.Round(hordeLimit.Elapsed.TotalSeconds) });
    var fieldLeft = await Command(fieldRejoined, fieldCharacter, "field-world-leave", "territory-leave", new { });
    True(fieldLeft.GetProperty("accepted").GetBoolean());
    var backInTown = await State(fieldRejoined, fieldCharacter);
    Equal("town", backInTown.GetProperty("location").GetString());
    Equal(130, backInTown.GetProperty("territory").GetProperty("territoryId").GetInt32());
    True(backInTown.GetProperty("character").GetProperty("run").ValueKind == JsonValueKind.Null);
    observations.Add(new { name = "field_world_leave_returns_to_uldah_poprange_and_ends_the_field_run", passed = true });
}
catch (Exception error)
{
    failed++;
    observations.Add(new { name = "field_world_http_failure", passed = false, error = error.ToString() });
}
finally
{
    if (!process.HasExited) { process.Kill(entireProcessTree: true); await process.WaitForExitAsync(); }
    process.Dispose();
}
process = StartServer();
try
{
    await WaitForHealth();
    using var anonymous = new HttpClient { BaseAddress = new Uri(url) };
    Equal(HttpStatusCode.Unauthorized, (await anonymous.GetAsync("/api/characters")).StatusCode);
    observations.Add(new { name = "bearer_authentication_required", passed = true });
    using var tankClient = await OpenClient();
    var tankProfile = (await Post(tankClient, "/api/characters", new { requestId = "create-tank", name = "測試斧術", jobId = "MRD" })).GetProperty("career");
    var tankId = tankProfile.GetProperty("characterId").GetString()!;
    Equal("limsa", tankProfile.GetProperty("originTownId").GetString());
    Equal("starter.mrd.axe", tankProfile.GetProperty("equipment").GetProperty("weapon").GetString());
    var lockedRoute = await tankClient.PostAsJsonAsync("/api/command", new { requestId = "locked-quarry",
        characterId = tankId, kind = "enter", args = new { routeId = "windcut.quarry", buildId = "mrd.foundation" } });
    Equal(HttpStatusCode.BadRequest, lockedRoute.StatusCode);
    Equal("dungeon-locked", JsonDocument.Parse(await lockedRoute.Content.ReadAsStringAsync()).RootElement.GetProperty("reason").GetString());
    Equal("town", (await State(tankClient,tankId)).GetProperty("location").GetString());
    var tankEntry = await Command(tankClient,tankId,"start-tank","enter",new { buildId = "mrd.foundation" });
    JsonElement TankActor(JsonElement response) => response.GetProperty("state").GetProperty("combat").GetProperty("actors")
        .EnumerateArray().Single(actor => actor.GetProperty("id").GetString() == tankId);
    // Skills open by level (user rule 2026-12-05): a Lv1 Marauder has Heavy Swing only; Defiance (Lv10), Rampart (Lv8)
    // and Tomahawk (Lv15) arrive at their TC sheet levels, so the stance is off and the tank tools are refused.
    True(!TankActor(tankEntry).GetProperty("tankStanceActive").GetBoolean());
    var tankKit = tankEntry.GetProperty("state").GetProperty("character").GetProperty("run").GetProperty("abilities");
    True(tankKit.TryGetProperty("mrd.heavy_swing", out _) && !tankKit.TryGetProperty("mrd.tomahawk", out _) &&
        !tankKit.TryGetProperty("tank.rampart", out _) && !tankKit.TryGetProperty("mrd.defiance", out _) && !tankKit.TryGetProperty("mrd.maim", out _));
    var toggle = await Command(tankClient,tankId,"toggle-stance","ability",new { abilityId = "mrd.defiance" });
    True(!toggle.GetProperty("accepted").GetBoolean());
    var reduce = await Command(tankClient,tankId,"mitigate","ability",new { abilityId = "tank.rampart" });
    True(!reduce.GetProperty("accepted").GetBoolean());
    observations.Add(new { name = "marauder_limsa_starter_axe_route_lock_and_tank_commands", passed = true });
    using var first = await OpenClient();
    using var second = await OpenClient();
    var characterA = (await Post(first, "/api/characters", new { requestId = "create-a", name = "測試甲", jobId = "THM" })).GetProperty("career").GetProperty("characterId").GetString()!;
    var healer = (await Post(second, "/api/characters", new { requestId = "create-b", name = "測試乙", jobId = "CNJ" })).GetProperty("career");
    var characterB = healer.GetProperty("characterId").GetString()!;
    Equal("gridania", healer.GetProperty("originTownId").GetString());
    Equal("starter.cnj.cane", healer.GetProperty("equipment").GetProperty("weapon").GetString());
    var repeated = await Post(first, "/api/characters", new { requestId = "create-a", name = "測試甲", jobId = "THM" });
    Equal(characterA, repeated.GetProperty("career").GetProperty("characterId").GetString());
    Equal("uldah", repeated.GetProperty("career").GetProperty("originTownId").GetString());
    Equal(HttpStatusCode.Forbidden, (await second.GetAsync("/api/state?characterId=" + characterA)).StatusCode);
    observations.Add(new { name = "character_creation_idempotency_and_owner_isolation", passed = true });
    var entered = await Command(first, characterA, "enter-a", "enter", new { buildId = "thm.foundation" });
    var newParty = entered.GetProperty("state");
    var partyId = newParty.GetProperty("partyId").GetString()!;
    var initialTeam = newParty.GetProperty("members").EnumerateArray().Where(member => member.GetProperty("isAi").GetBoolean()).ToArray();
    // CompanionPlanner (no duplicate of the leader's track): tank MRD, healer CNJ and the first other damage class, ARC.
    True(initialTeam.Select(member => member.GetProperty("jobId").GetString()).Order().SequenceEqual(["ARC", "CNJ", "MRD"]));
    var initialTank = initialTeam.Single(member => member.GetProperty("jobId").GetString() == "MRD").GetProperty("actorId").GetString();
    var initialHealer = initialTeam.Single(member => member.GetProperty("jobId").GetString() == "CNJ").GetProperty("actorId").GetString();
    await Command(second, characterB, "join-b", "party-join", new { partyId, buildId = "cnj.foundation" });
    await Command(second, characterB, "join-b", "party-join", new { partyId, buildId = "cnj.foundation" });
    var joined = await State(first, characterA);
    Equal(4, joined.GetProperty("members").GetArrayLength());
    Equal(2, joined.GetProperty("members").EnumerateArray().Count(member => member.GetProperty("isAi").GetBoolean()));
    var mixed = joined.GetProperty("members").EnumerateArray().ToArray();
    True(mixed.Any(member => member.GetProperty("actorId").GetString() == initialTank) &&
        !mixed.Any(member => member.GetProperty("actorId").GetString() == initialHealer) &&
        mixed.Any(member => member.GetProperty("actorId").GetString() == characterB && member.GetProperty("jobId").GetString() == "CNJ"));
    observations.Add(new { name = "new_thaumaturge_adds_tank_healer_damage_ai_and_human_healer_replaces_only_its_role", passed = true });
    observations.Add(new { name = "two_humans_and_two_ai_share_authoritative_party", passed = true });
    await Command(first, characterA, "disable-auto-a", "autocast", new { enabled = false });
    await Task.Delay(2800);
    var beforeManual = await State(first, characterA);
    var targetId = beforeManual.GetProperty("combat").GetProperty("enemies")[0].GetProperty("id").GetString();
    var manual = new { abilityId = "thm.blizzard", targetId };
    var acceptedManual = await Command(first, characterA, "manual-a", "ability", manual);
    True(acceptedManual.GetProperty("accepted").GetBoolean());
    var manualAgain = await Command(first, characterA, "manual-a", "ability", manual);
    True(manualAgain.GetProperty("accepted").GetBoolean());
    await Command(first, characterA, "move-while-casting", "move", new { x = 1, z = 0 });
    await Task.Delay(100);
    var movingCastState = await State(first, characterA);
    var movingCaster = movingCastState.GetProperty("combat").GetProperty("actors").EnumerateArray().Single(actor => actor.GetProperty("id").GetString() == characterA);
    True(movingCaster.GetProperty("cast").ValueKind == JsonValueKind.Object);
    True(Math.Abs(movingCaster.GetProperty("movementMultiplier").GetDouble() - 0.45) < 0.001);
    True(movingCaster.TryGetProperty("abilityCooldowns", out _) && movingCaster.TryGetProperty("polyglotMaximum", out _));
    await Command(first, characterA, "stop-casting-movement", "move", new { x = 0, z = 0 });
    observations.Add(new { name = "hardcast_continues_moving_at_45_percent_and_resource_hud_snapshot", passed = true });
    await Task.Delay(2800);
    await Command(first, characterA, "manual-a", "ability", manual);
    var afterManual = await State(first, characterA);
    var actorA = afterManual.GetProperty("combat").GetProperty("actors").EnumerateArray().Single(actor => actor.GetProperty("id").GetString() == characterA);
    True(actorA.GetProperty("cast").ValueKind == JsonValueKind.Null);
    await Command(first, characterA, "enable-auto-a", "autocast", new { enabled = true });
    observations.Add(new { name = "manual_cast_retries_do_not_start_duplicate_casts", passed = true });
    using (var socket = new ClientWebSocket())
    {
        socket.Options.SetRequestHeader("Authorization", first.DefaultRequestHeaders.Authorization!.ToString());
        await socket.ConnectAsync(new Uri(url.Replace("http:", "ws:", StringComparison.Ordinal) + "/api/stream?characterId=" + characterA), CancellationToken.None);
        var frame = await Receive(socket);
        Equal("state", frame.GetProperty("type").GetString());
        Equal(characterA, frame.GetProperty("state").GetProperty("character").GetProperty("career").GetProperty("characterId").GetString());
        await socket.CloseAsync(WebSocketCloseStatus.NormalClosure, "test reconnect", CancellationToken.None);
    }
    var token = first.DefaultRequestHeaders.Authorization!.Parameter!;
    using var resumed = await OpenClient(token);
    var resumedCharacters = await Get(resumed, "/api/characters");
    Equal(characterA, resumedCharacters.GetProperty("characters")[0].GetProperty("characterId").GetString());
    observations.Add(new { name = "websocket_snapshot_and_token_resume_keep_character", passed = true });
    var rejected = await first.PostAsJsonAsync("/api/command", new { requestId = "cheat-xp", characterId = characterA, kind = "grant-xp", args = new { amount = 999999 } });
    Equal(HttpStatusCode.BadRequest, rejected.StatusCode);
    observations.Add(new { name = "client_cannot_grant_experience_or_boss_rewards", passed = true });

    var hadChoice = false;
    var intermissionSeen = false;
    var observedEncounters = new HashSet<string>();
    var observedEnemies = new HashSet<string>();
    var observedNativeVariants = new HashSet<string>();
    string? rejectedPod=null;
    var deadline = Stopwatch.StartNew();
    while (deadline.Elapsed < TimeSpan.FromSeconds(110))
    {
        var state = await State(first, characterA);
        var run = state.GetProperty("character").GetProperty("run");
        if (!intermissionSeen && run.GetProperty("intermission") is {ValueKind:JsonValueKind.Object} rest &&
            rest.GetProperty("status").GetString() == "pending")
        {
            var choiceId = rest.GetProperty("id").GetString();
            var safeArgs = new {choiceId,option="safe"};
            var before = run.GetProperty("rerollsRemaining").GetInt32();
            await Command(first,characterA,"safe-a","intermission",safeArgs);
            var safeAgain = await Command(first,characterA,"safe-a","intermission",safeArgs);
            var after = safeAgain.GetProperty("state").GetProperty("character").GetProperty("run");
            Equal(before+1,after.GetProperty("rerollsRemaining").GetInt32());
            Equal("safe",after.GetProperty("intermission").GetProperty("status").GetString());
            var other = (await State(second,characterB)).GetProperty("character").GetProperty("run");
            var own = other.GetProperty("intermission");
            Equal("pending",own.GetProperty("status").GetString());
            True(own.GetProperty("id").GetString()!=choiceId);
            var trial = await Command(second,characterB,"trial-b","intermission",new {choiceId=own.GetProperty("id").GetString(),option="trial"});
            Equal("trial",trial.GetProperty("state").GetProperty("character").GetProperty("run").GetProperty("intermission").GetProperty("status").GetString());
            intermissionSeen = true;
        }
        observedEncounters.Add(state.GetProperty("combat").GetProperty("encounterId").GetString()!);
        foreach (var enemy in state.GetProperty("combat").GetProperty("enemies").EnumerateArray())
        {
            var enemyId = enemy.GetProperty("id").GetString()!;
            observedEnemies.Add(enemyId);
            if(rejectedPod==null && enemyId.StartsWith("fleshy-pod:",StringComparison.Ordinal) && enemy.GetProperty("health").GetInt32()>0)
            {
                Equal("小食腐獸苞",enemy.GetProperty("name").GetString());
                True(!enemy.GetProperty("targetable").GetBoolean());
                var denied=await Command(first,characterA,"pod-target","target",new {targetId=enemyId});
                True(!denied.GetProperty("accepted").GetBoolean());
                Equal("invalid-living-target",denied.GetProperty("reason").GetString());
                rejectedPod=enemyId;
            }
            if (enemyId.StartsWith("coeurl-nine-tails-", StringComparison.Ordinal)) VerifyNative(enemy, "m0005b0001", 1, 1, "flower");
            else if (enemyId.StartsWith("guard-vine-", StringComparison.Ordinal)) VerifyNative(enemy, "m0005b0001", 2, 0.5, "vine");
            else if (enemyId == "graffias") VerifyNative(enemy, "m0001b0003", 2, 2.5, "boss");
            else if (enemyId.StartsWith("graffias-add-", StringComparison.Ordinal)) VerifyNative(enemy, "m0001b0003", 1, 1.5, "add");
        }
        if (run.GetProperty("phase").GetString() == "completed") break;
        if (run.GetProperty("phase").GetString() == "failed") throw new Exception("The normal two-human/AI encounter failed before completion.");
        if (run.GetProperty("offers").ValueKind == JsonValueKind.Object)
        {
            var offers = run.GetProperty("offers");
            var option = offers.GetProperty("options")[0];
            var beforeTick = state.GetProperty("combat").GetProperty("tick").GetInt64();
            await Task.Delay(300);
            var peer = await State(second, characterB);
            if (peer.GetProperty("combat").GetProperty("tick").GetInt64() <= beforeTick) throw new Exception("Another character's upgrade paused the combat clock.");
            var id = "choice-a-" + run.GetProperty("choiceNumber").GetInt32();
            var selection = new { offerId = offers.GetProperty("id").GetString(), abilityId = option.GetProperty("abilityId").GetString(),
                replacementAbilityId = option.GetProperty("replacementRequired").GetBoolean() ? option.GetProperty("replaceableAbilityIds")[0].GetString() : null };
            await Command(first, characterA, id, "select", selection);
            await Command(first, characterA, id, "select", selection);
            hadChoice = true;
        }
        await Task.Delay(100);
    }
    var completed = await State(first, characterA);
    Equal("completed", completed.GetProperty("character").GetProperty("run").GetProperty("phase").GetString());
    True(hadChoice && observedEncounters.Count == 3);
    var completedRun = completed.GetProperty("character").GetProperty("run");
    Equal(completedRun.GetProperty("requiredBossIds").GetArrayLength(), completedRun.GetProperty("defeatedBosses").GetArrayLength());
    if (observedEncounters.Contains("totorak.coeurl-one"))
    {
        if(rejectedPod!=null)
            observations.Add(new {name="production_three_stage_route_rejected_the_untargetable_native_graffias_pod",passed=true,pod=rejectedPod});
        True(observedEnemies.Contains("guard-vine-1") && observedEnemies.Contains("graffias-tail") && observedEnemies.Contains("graffias-add-80-a") && observedEnemies.Contains("graffias-add-30-a"));
        observations.Add(new { name = "wiki_three_bosses_threshold_adds_and_targetable_tail_observed", passed = true });
        Equal(4, observedNativeVariants.Count);
        observations.Add(new { name = "four_verified_native_variants_and_source_scales_survive_http_snapshots", passed = true });
    }
    observations.Add(new { name = "real_time_experience_draft_no_global_pause_and_three_encounters", passed = true });
    var runId = completed.GetProperty("character").GetProperty("run").GetProperty("id").GetString()!;
    var settlementA = await Command(first, characterA, "settle-a", "settle", new { runId });
    await Command(first, characterA, "settle-a", "settle", new { runId });
    var settlementAAgain = await Command(first, characterA, "settle-a-other", "settle", new { runId });
    Equal(settlementA.GetProperty("result").GetProperty("careerExperienceAwarded").GetInt64(), settlementAAgain.GetProperty("result").GetProperty("careerExperienceAwarded").GetInt64());
    Equal("town", settlementAAgain.GetProperty("state").GetProperty("location").GetString());
    Equal(1, settlementAAgain.GetProperty("state").GetProperty("character").GetProperty("career").GetProperty("dungeonClears").GetProperty("totorak.study").GetInt32());
    var endB = await State(second, characterB);
    True(intermissionSeen && endB.GetProperty("character").GetProperty("run").GetProperty("intermission")
        .GetProperty("status").GetString() is "succeeded" or "failed");
    observations.Add(new {name="two_humans_choose_separate_idempotent_safe_and_trial_without_stopping_stage_progress",passed=true,
        trialResult=endB.GetProperty("character").GetProperty("run").GetProperty("intermission").GetProperty("status").GetString()});
    var runB = endB.GetProperty("character").GetProperty("run").GetProperty("id").GetString();
    await Command(second, characterB, "settle-b", "settle", new { runId = runB });
    observations.Add(new { name = "server_combat_grants_one_persistent_settlement_and_returns_town", passed = true });
    // Server-authoritative town location: walk a little in Ul'dah 130 with town-move, stop, then hard-kill/restart below.
    var townBefore = (await State(first, characterA)).GetProperty("territory");
    Equal(130, townBefore.GetProperty("territoryId").GetInt32());
    Equal("ffxiv-world-metres-y-up", townBefore.GetProperty("frame").GetString());
    Equal(7, townBefore.GetProperty("exits").GetArrayLength());
    // Client loading hold: the town presence started with this state; the client reports it finished loading.
    True(townBefore.TryGetProperty("loading", out _));
    True((await Command(first, characterA, "town-ready", "territory-ready", new { })).GetProperty("accepted").GetBoolean());
    var townStart = (await State(first, characterA)).GetProperty("territory").GetProperty("self");
    for (var step = 0; step < 3; step++)
    {
        True((await Command(first, characterA, "town-walk-" + step, "town-move", new { x = 0, z = -1 })).GetProperty("accepted").GetBoolean());
        await Task.Delay(250);
    }
    await Task.Delay(1200);
    var townStopped = (await State(first, characterA)).GetProperty("territory").GetProperty("self");
    True(!townStopped.GetProperty("moving").GetBoolean());
    var townWalked = townStart.GetProperty("z").GetDouble() - townStopped.GetProperty("z").GetDouble();
    True(townWalked > 1 && townWalked < 6);
    True(townStopped.TryGetProperty("y", out _) && townStopped.TryGetProperty("facing", out _));
    observations.Add(new { name = "town_move_walks_the_character_server_side_with_y_and_facing", passed = true, walkedMeters = Math.Round(townWalked, 2) });

    process.Kill(entireProcessTree: true);
    await process.WaitForExitAsync();
    process.Dispose();
    process = StartServer();
    await WaitForHealth();
    using var afterRestart = await OpenClient(token);
    using var healerAfterRestart = await OpenClient(second.DefaultRequestHeaders.Authorization!.Parameter);
    var returnedHealer = await State(healerAfterRestart, characterB);
    Equal("town", returnedHealer.GetProperty("location").GetString());
    Equal("gridania", returnedHealer.GetProperty("character").GetProperty("career").GetProperty("originTownId").GetString());
    observations.Add(new { name = "distinct_birth_towns_and_healer_equipment_survive_a_mixed_party_clear_and_restart", passed = true });
    // Since 2026-12-05 every baked town is served from data/territories/served-index.json: a Gridania birth town gets its
    // town presence in New Gridania 132 (the served town holding the city aetheryte, row 2), not the Ul'dah 130 frame.
    var gridaniaTerritory = returnedHealer.GetProperty("territory");
    True(gridaniaTerritory.ValueKind == JsonValueKind.Object);
    Equal(132, gridaniaTerritory.GetProperty("territoryId").GetInt32());
    Equal("town", gridaniaTerritory.GetProperty("kind").GetString());
    True(gridaniaTerritory.GetProperty("stations").GetArrayLength() == 0);
    var gridaniaMove = await Command(healerAfterRestart, characterB, "gridania-town-move", "town-move", new { x = 1, z = 0 });
    True(gridaniaMove.GetProperty("accepted").GetBoolean());
    observations.Add(new { name = "town_presence_serves_the_gridania_birth_town_from_data", passed = true });
    // Travel commands through the host (AuthorityHost case blocks, reply envelope, receipts).
    // Rule refusals arrive as HTTP 400 with {accepted:false, reason, detail}.
    async Task<JsonElement> Refused(HttpClient client, string requestId, string kind, object args)
    {
        var response = await client.PostAsJsonAsync("/api/command", new { requestId, characterId = characterB, kind, args });
        Equal(HttpStatusCode.BadRequest, response.StatusCode);
        return JsonDocument.Parse(await response.Content.ReadAsStringAsync()).RootElement.Clone();
    }
    var unattuned = await Refused(healerAfterRestart, "gridania-teleport-unattuned", "teleport", new { aetheryteId = 8 });
    True(!unattuned.GetProperty("accepted").GetBoolean());
    Equal("teleport-not-attuned", unattuned.GetProperty("reason").GetString());
    var go133 = await Command(healerAfterRestart, characterB, "gridania-go-133", "territory-go", new { territoryId = 133 });
    True(go133.GetProperty("accepted").GetBoolean());
    var goTerritory = go133.GetProperty("state").GetProperty("territory");
    Equal(133, goTerritory.GetProperty("territoryId").GetInt32());
    True(goTerritory.GetProperty("loading").GetBoolean());
    var goAgain = await Command(healerAfterRestart, characterB, "gridania-go-133", "territory-go", new { territoryId = 133 });
    True(goAgain.GetProperty("accepted").GetBoolean());
    True(goAgain.GetProperty("result").GetProperty("travel").GetProperty("replayed").GetBoolean());
    Equal(133, goAgain.GetProperty("state").GetProperty("territory").GetProperty("territoryId").GetInt32());
    var goConflict = await Refused(healerAfterRestart, "gridania-go-133", "territory-go", new { territoryId = 132 });
    True(!goConflict.GetProperty("accepted").GetBoolean());
    observations.Add(new { name = "travel_commands_through_the_host_reply_refuse_and_replay", passed = true,
        conflictReason = goConflict.GetProperty("reason").GetString() });
    var saved = await State(afterRestart, characterA);
    Equal("town", saved.GetProperty("location").GetString());
    var townRestored = saved.GetProperty("territory").GetProperty("self");
    foreach (var axis in new[] { "x", "y", "z" })
        True(Math.Abs(townRestored.GetProperty(axis).GetDouble() - townStopped.GetProperty(axis).GetDouble()) < 0.01);
    observations.Add(new { name = "town_position_survives_a_hard_killed_server_restart", passed = true });
    Equal(1, saved.GetProperty("character").GetProperty("career").GetProperty("dungeonClears").GetProperty("totorak.study").GetInt32());
    await Command(afterRestart, characterA, "settle-a-after-restart", "settle", new { runId });
    var next = await Command(afterRestart, characterA, "enter-next", "enter", new { buildId = "thm.foundation",routeId="windcut.quarry" });
    Equal(1, next.GetProperty("state").GetProperty("character").GetProperty("run").GetProperty("level").GetInt32());
    True(next.GetProperty("state").GetProperty("character").GetProperty("run").GetProperty("permanentLevelAtEntry").GetInt32() > 1);
    observations.Add(new { name = "process_restart_resume_reward_deduplication_and_next_run_reset", passed = true });
    var freshRun = next.GetProperty("state").GetProperty("character").GetProperty("run");
    True(freshRun.GetProperty("intermission").ValueKind == JsonValueKind.Null && freshRun.GetProperty("rerollsRemaining").GetInt32() == 3);
    JsonElement activeChoice = default;
    var limit = Stopwatch.StartNew();
    while (limit.Elapsed < TimeSpan.FromSeconds(55))
    {
        var current = (await State(afterRestart,characterA)).GetProperty("character").GetProperty("run");
        activeChoice = current.GetProperty("intermission");
        if (activeChoice.ValueKind == JsonValueKind.Object) break;
        await Task.Delay(120);
    }
    Equal("pending",activeChoice.GetProperty("status").GetString());
    Equal(1475L,activeChoice.GetProperty("finalBonusCareerXp").GetInt64());
    True(activeChoice.GetProperty("finalEncounter").GetBoolean());
    var trialArgs = new {choiceId=activeChoice.GetProperty("id").GetString(),option="trial"};
    await Command(afterRestart,characterA,"restore-trial","intermission",trialArgs);
    process.Kill(entireProcessTree:true);
    await process.WaitForExitAsync();
    process.Dispose();
    // An early V3.1 active run saved the decision and target but had no final-boss reward fields.
    var savePath = Path.Combine(data,"careers.json");
    var envelope = JsonNode.Parse(File.ReadAllText(savePath))!;
    var payload = JsonNode.Parse(envelope["payload"]!.GetValue<string>())!;
    var legacy = payload["runs"]![freshRun.GetProperty("id").GetString()!]!["intermission"]!.AsObject();
    True(legacy.Remove("finalEncounter") && legacy.Remove("finalBonusCareerXp"));
    var legacySave = payload.ToJsonString();
    envelope["payload"] = legacySave;
    envelope["sha256"] = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(legacySave)));
    File.WriteAllText(savePath,envelope.ToJsonString());
    process = StartServer();
    await WaitForHealth();
    using var rejoined = await OpenClient(token);
    var recovered = await State(rejoined,characterA);
    var recoveredIntermission = recovered.GetProperty("character").GetProperty("run").GetProperty("intermission");
    Equal("trial",recoveredIntermission.GetProperty("status").GetString());
    Equal(1475L,recoveredIntermission.GetProperty("finalBonusCareerXp").GetInt64());
    Equal(trialArgs.choiceId,recoveredIntermission.GetProperty("id").GetString());
    Equal(activeChoice.GetProperty("nextEncounterId").GetString(),recovered.GetProperty("combat").GetProperty("encounterId").GetString());
    var retried = await Command(rejoined,characterA,"restore-trial","intermission",trialArgs);
    Equal(3,retried.GetProperty("state").GetProperty("character").GetProperty("run").GetProperty("rerollsRemaining").GetInt32());
    observations.Add(new {name="live_accepted_trial_and_its_next_encounter_survive_process_restart_and_retried_input",passed=true});
    var quarryLimit = Stopwatch.StartNew();
    // Check the evade-only reward independently of this character's cast-position policy.
    await Command(rejoined,characterA,"quarry-evade-cast","autocast",new {enabled=false});
    JsonElement quarry = default;
    while (quarryLimit.Elapsed < TimeSpan.FromSeconds(80))
    {
        var current = await State(rejoined,characterA);
        quarry = current.GetProperty("character").GetProperty("run");
        if (quarry.GetProperty("phase").GetString() != "active") break;
        var fight = current.GetProperty("combat");
        var point = fight.GetProperty("actors").EnumerateArray().Single(a => a.GetProperty("id").GetString()==characterA).GetProperty("position");
        var x = point.GetProperty("x").GetDouble();
        var z = point.GetProperty("z").GetDouble();
        var warnings = fight.GetProperty("enemies").EnumerateArray().Select(e => e.GetProperty("telegraph"))
            .Where(w => w.ValueKind==JsonValueKind.Object).ToArray();
        var candidates = from dx in Enumerable.Range(-4,9) from dz in Enumerable.Range(-4,9)
            let px = x+dx let pz = z+dz
            where Math.Abs(px)<10 && Math.Abs(pz)<9 && dx*dx+dz*dz<=16
            let danger = warnings.Count(w => {
                var origin = w.GetProperty("origin");
                var distance = Math.Sqrt(Math.Pow(px-origin.GetProperty("x").GetDouble(),2)+Math.Pow(pz-origin.GetProperty("z").GetDouble(),2));
                return distance < w.GetProperty("radius").GetDouble()+1 &&
                    (w.GetProperty("shape").GetString()!="donut" || distance > w.GetProperty("innerRadius").GetDouble()-1); })
            orderby danger,Math.Pow(px+8,2)+Math.Pow(pz-8,2)
            select (dx,dz);
        var restingOutsideWarnings = warnings.Length != 0 && warnings.All(w => {
            var center = w.GetProperty("origin");
            return Math.Pow(x-center.GetProperty("x").GetDouble(),2)+Math.Pow(z-center.GetProperty("z").GetDouble(),2) >
                Math.Pow(w.GetProperty("radius").GetDouble()+0.85,2); });
        var move = restingOutsideWarnings ? (dx:0,dz:0) : candidates.First();
        await Command(rejoined,characterA,"quarry-move-"+fight.GetProperty("tick").GetInt64(),"move",new {x=Math.Sign(move.dx),z=Math.Sign(move.dz)});
        await Task.Delay(150);
    }
    Equal("completed",quarry.GetProperty("phase").GetString());
    Equal("succeeded",quarry.GetProperty("intermission").GetProperty("status").GetString());
    var finishedArgs = new {runId=quarry.GetProperty("id").GetString()};
    var settledQuarry = (await Command(rejoined,characterA,"quarry-settle","settle",finishedArgs)).GetProperty("result");
    Equal(1475L,settledQuarry.GetProperty("intermissionCareerExperience").GetInt64());
    Equal(quarry.GetProperty("earnedCareerExperience").GetInt64()+5900+1475,settledQuarry.GetProperty("careerExperienceAwarded").GetInt64());
    var repeatedQuarry = (await Command(rejoined,characterA,"quarry-settle-again","settle",finishedArgs)).GetProperty("result");
    Equal(settledQuarry.GetProperty("careerExperienceAwarded").GetInt64(),repeatedQuarry.GetProperty("careerExperienceAwarded").GetInt64());
    observations.Add(new {name="real_unlocked_quarry_final_trial_survives_restart_dodges_and_settles_source_route_bonus_once",passed=true,bonus=1475});
    void VerifyNative(JsonElement enemy, string modelName, int variant, double scale, string kind)
    {
        var path = enemy.GetProperty("nativeModelPath").GetString()!;
        True(path.EndsWith("/model/" + modelName + ".mdl", StringComparison.Ordinal) && !path.Contains('@'));
        Equal(variant, enemy.GetProperty("nativeMaterialVariant").GetInt32());
        True(Math.Abs(scale - enemy.GetProperty("modelScale").GetDouble()) < 0.0001);
        observedNativeVariants.Add(kind);
    }
}
catch (Exception error)
{
    failed++;
    observations.Add(new { name = "integration_failure", passed = false, error = error.ToString() });
}
finally
{
    if (!process.HasExited) { process.Kill(entireProcessTree: true); await process.WaitForExitAsync(); }
    process.Dispose();
    var report = new { schemaVersion = 1, executedAtUtc = DateTimeOffset.UtcNow,
        scope = "Actual loopback HTTP and WebSocket host with two clients, source-audited THM skills, normal combat rewards and persistent settlement. No visual or human quality acceptance.",
        passed = observations.Count - failed - observations.Count(o => o.GetType().GetProperty("skipped") is not null), failed, skipped = observations.Count(o => o.GetType().GetProperty("skipped") is not null), elapsedSeconds = watch.Elapsed.TotalSeconds, checks = observations };
    var evidenceName = Environment.GetEnvironmentVariable("FFXIV_SERVER_TEST_EVIDENCE") ?? "server-checks-v31.json";
    File.WriteAllText(Path.Combine(project, "evidence", Path.GetFileName(evidenceName)), JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
    File.WriteAllText(Path.Combine(data, "server.log"), log.ToString());
    Console.WriteLine(JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
}
return failed == 0 ? 0 : 1;

Process StartServer(string? dataDirectory = null)
{
    var start = new ProcessStartInfo(dotnet) { UseShellExecute = false, CreateNoWindow = true,
        RedirectStandardOutput = true, RedirectStandardError = true, WorkingDirectory = project };
    foreach (var argument in new[] { serverDll, "--project-root", project, "--data-directory", dataDirectory ?? data, "--listen", url }) start.ArgumentList.Add(argument);
    start.Environment["DOTNET_CLI_HOME"] = Path.Combine(workspace, "work/engine_route/dotnet-home");
    start.Environment["Logging__LogLevel__Default"] = "Warning";
    var server = Process.Start(start) ?? throw new Exception("Server did not start.");
    server.OutputDataReceived += (_, message) => { if (message.Data is not null) lock (log) log.AppendLine(message.Data); };
    server.ErrorDataReceived += (_, message) => { if (message.Data is not null) lock (log) log.AppendLine(message.Data); };
    server.BeginOutputReadLine();
    server.BeginErrorReadLine();
    return server;
}
async Task WaitForHealth()
{
    using var client = new HttpClient { BaseAddress = new Uri(url), Timeout = TimeSpan.FromSeconds(1) };
    for (var i = 0; i < 100; i++)
    {
        if (process.HasExited) throw new Exception("Server exited during startup. " + log);
        try { if ((await client.GetAsync("/health")).IsSuccessStatusCode) return; }
        catch (HttpRequestException) { }
        catch (TaskCanceledException) { }
        await Task.Delay(100);
    }
    throw new Exception("Server health timeout. " + log);
}
async Task<HttpClient> OpenClient(string? resumeToken = null)
{
    var client = new HttpClient { BaseAddress = new Uri(url) };
    var session = await Post(client, "/api/session", new { resumeToken });
    client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", session.GetProperty("token").GetString());
    return client;
}
static async Task<JsonElement> Post(HttpClient client, string endpoint, object body)
{
    var response = await client.PostAsJsonAsync(endpoint, body);
    var text = await response.Content.ReadAsStringAsync();
    if (!response.IsSuccessStatusCode) throw new Exception(endpoint + " " + response.StatusCode + " " + text);
    return JsonDocument.Parse(text).RootElement.Clone();
}
static async Task<JsonElement> Get(HttpClient client, string endpoint)
{
    var response = await client.GetAsync(endpoint);
    var text = await response.Content.ReadAsStringAsync();
    if (!response.IsSuccessStatusCode) throw new Exception(endpoint + " " + response.StatusCode + " " + text);
    return JsonDocument.Parse(text).RootElement.Clone();
}
static Task<JsonElement> State(HttpClient client, string character) => Get(client, "/api/state?characterId=" + character);
static Task<JsonElement> Command(HttpClient client, string character, string requestId, string kind, object args) =>
    Post(client, "/api/command", new { requestId, characterId = character, kind, args });
static async Task<JsonElement> Receive(ClientWebSocket socket)
{
    var bytes = new List<byte>();
    var buffer = new byte[16384];
    using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(10));
    WebSocketReceiveResult frame;
    do
    {
        frame = await socket.ReceiveAsync(buffer, timeout.Token);
        bytes.AddRange(buffer.Take(frame.Count));
    } while (!frame.EndOfMessage);
    return JsonDocument.Parse(Encoding.UTF8.GetString(bytes.ToArray())).RootElement.Clone();
}
static void True(bool value) { if (!value) throw new Exception("Expected true."); }
static void Equal<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"Expected {expected}, got {actual}.");
}
static string FindProject()
{
    var directory = new DirectoryInfo(Directory.GetCurrentDirectory());
    while (directory is not null)
    {
        if (File.Exists(Path.Combine(directory.FullName, "docs/MASTER-SPEC-V3.1.md"))) return directory.FullName;
        var nested = Path.Combine(directory.FullName, "outputs/FFXIVReimagined");
        if (File.Exists(Path.Combine(nested, "docs/MASTER-SPEC-V3.1.md"))) return nested;
        directory = directory.Parent;
    }
    throw new Exception("Project root was not found.");
}
