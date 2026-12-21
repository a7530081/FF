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
        if ((!a.SelfTest || argv.Contains("--integration-check")) && !LocalServiceProfile.Apply()) return 2;
        if (argv.Contains("--integration-check")) return LocalIntegrationCheck.Run(a.ProjectRoot);
        if (a.SelfTest) return SelfTest.Run(a);
        Console.WriteLine(QuestSwitches.Line());   // E26-intro: once per host start (the front prints the same line)
        using var bridge = new Bridge(a) { QuestTrialIds = QuestTrial.FromEnvironment() };   // E26-testplay: OF_QUEST_TRIAL is read here only (self-test bridges never get it)
        bridge.OpeningNoExit = Environment.GetEnvironmentVariable(Bridge.OpeningNoExitSwitch) == "1";   // E26-fix: OF_OPENING_NO_EXIT is read here only (self-test bridges keep false)
        bridge.StationSwitches = StationTrial.FromEnvironment();   // E26-stations: OF_QUEST_EVENT_ENEMIES / OF_QUEST_BATTLE are read here only (self-test bridges keep Off)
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
    public bool ExplicitTerritory { get; init; }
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
            !argv.Contains("--warp-move") && !argv.Contains("--self-test")) { ExplicitTerritory = argv.Contains("--territory") };
    }
}

/// <summary>One bridge = one character, one front connection at a time.</summary>
public sealed partial class Bridge : IDisposable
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
    private string? townPositionOwner;
    private Vector3 townFeet; private double townFacing; private bool townArmed = true;
    private bool inCombat;
    private long nextEngageTick;
    private readonly BridgeOperations operations = new();
    internal readonly record struct PartyEntry(string id, string name, string jobId, int level);
    private PartyEntry[] lastParty = [];

    internal static bool UpdateParty(ref PartyEntry[] previous, PartyEntry[] next)
    {
        if (previous.SequenceEqual(next)) return false;
        previous = next;
        return true;
    }
    public bool Auto { get; private set; } = true;
    private bool wantAllies;
    /// <summary>E5: the front reported the client finished loading (`ready`); auto-engage waits for it (re-armed on zone change).</summary>
    private bool clientReady;
    private int shownLevel = 1; private long shownExp;
    private bool playerDown;
    private JobEventBridge? jobEvents;
    private QuestHost? questHost;   // events lane: quest log / aetherytes / shops (RunService.Quests.cs), see work/lane-events/PATCH.md
    private E27ShopsWire? e27Shops;     // E27 wire-shops: buy-back shop check, null unless OF_SHOP_BUYBACK_VALIDATE=1 (E27/E27ShopsWire.cs)
    private InventoryHost? inventory;   // items lane: TC container/slot inventory (RunService.Items.cs), see work/lane-items/PATCH.md
    private E27.RepairMateriaHost? e27Repair;   // E27 wire-repair-materia (OF_REPAIR=1, default off): work/e27/lanes/wire-repair-materia/FINAL/HOOKS.md
    private EstateHost? estateHost;
    private DutyDifficultyHost? difficultyHost;
    private ExpansionDutyHost? expansionDuties;
    private DutyHost? dutyHost;         // E16 lane-duty merge, only with OF_DUTY=1 (default path untouched), see work/lane-duty/PATCH.md
    private QuestContest.Attempt? contestAttempt;
    private QuestContest.Victory? contestVictory;
    private QuestBattleInstanceHost? qbInstance;   // E27 quest-battle, only with OF_QUEST_BATTLE=instance (QuestBattleInstanceHost.cs)
    private StoreHost? storeHost;       // store lane (work/lane-store-impl): 水晶商城 (改編), only with OF_STORE=1
    private E27.GatheringWireHost? gatherHost;   // E27 wire-gathering (work/e27/lanes/wire-gathering): only with OF_GATHER=1
    private E27.CraftingWireHost? craftHost;   // E27 wire-crafting (E27/CraftingWire.cs), only with OF_CRAFT=1; manual settlement also needs OF_CRAFT_MANUAL=1
    private E27AdaptMarketHost? marketHost;   // E27 adapt-market (改編): NPC-simulated market board, only with OF_E27_MARKET=1
    private MailHost? mailHost;         // adapt-mail (work/e27/lanes/adapt-mail): 莫古利信箱 (改編), only with OF_ADAPT_MAIL=1
    private E27.ChocoboCompanion? e27Chocobo;   // E27 c5-sys-chocobo-companion (OF_E27_CHOCOBO_COMPANION=1 only), work/e27/lanes/c5-sys-chocobo-companion/HOOKS.md
    private TravelHost? travelHost;     // travel lane (E14 merge): teleport / zone line / mounts (RunService.Travel.cs), see work/lane-travel/PATCH.md
    private E27.TeleportWire? e27Teleport;   // E27 wire-teleport (OF_E27_TELEPORT=1 only): aethernet source-territory guard, work/e27/lanes/wire-teleport/HOOKS.md
    // E26-opening (OF_OPENING=1, default off; read once per host instance): the opening territories 181 / 182 / 183 are served as their own maps,
    // a NEW career starts there, exits are refused there and accepting the next main quest moves the character to the city. Off: nothing below runs.
    private readonly bool openingOn = OpeningData.SwitchOn;
    // E26-intro (OF_QUEST_INTRO=1, default off; read once per host instance): the 冒險者入門 quests get per-ToDo rules (RunService.IntroTour.cs)
    private readonly bool introOn = IntroTourTable.SwitchOn;
    // E26-cutflags (OF_OPENING_EXIT=1 with OF_OPENING=1, default off; read once per host instance): PopRange arrival and deferred opening exit (OpeningExit.cs)
    private readonly OpeningExit? openingExit = OpeningData.SwitchOn && OpeningExitData.SwitchOn ? new OpeningExit() : null;
    // E26-ranges (OF_QUEST_RANGE=1 / OF_ROOM_WARP=1, default off; each read once per host instance): the quest op "range" (RunService.QuestRange.cs)
    // and the indoor room doors (RoomWarpHost.cs, loaded in Load). Off: no table is attached and the "room-warp" message has no case.
    private readonly bool rangeOn = QuestRangeTable.SwitchOn;
    private readonly bool roomWarpOn = RoomWarpHost.SwitchOn;
    private RoomWarpHost? roomWarps;
    private readonly GoldSaucerHost? saucer = GoldSaucerHost.SwitchOn ? new GoldSaucerHost() : null;   // E27 wire-gold-saucer (OF_SAUCER=1, default off; E27/GoldSaucerHost.cs)
    private readonly E27.HousingHost? housingHost = E27.HousingHost.FromEnvironment(Console.WriteLine);   // E27 wire-housing (OF_HOUSING=1, default off): E27/HousingHost.cs
    private TreasureHuntHost? treasureHunt;   // E27 c5-sys-treasure-hunt (OF_TREASURE_HUNT=1, default off; E27/TreasureHuntHost.cs)
    private E27.BeastTribeHost? e27Tribes;   // E27 c5-sys-beast-tribes (OF_TRIBE=1 only): 友好部族 ledger, work/e27/lanes/c5-sys-beast-tribes/HOOKS.md
    /// <summary>E26-testplay (OF_QUEST_TRIAL, default empty = off): trial quest ids, set by Program.Main only. Empty: nothing below changes.</summary>
    public IReadOnlyList<int> QuestTrialIds { get; init; } = [];
    /// <summary>E26-fix (OF_OPENING_NO_EXIT=1, default off, effective only with OF_OPENING=1; set by Program.Main only before Load): the two E26-duty
    /// guards (no duty registration and no `travel to` test aid from an opening territory). False: OF_OPENING=1 alone behaves as at c7c326c.</summary>
    public const string OpeningNoExitSwitch = "OF_OPENING_NO_EXIT";
    public bool OpeningNoExit { get; set; }
    /// <summary>E26-stations (default Off): trial switches of StationTrial.cs, set by Program.Main only before Load. Off: nothing below changes.</summary>
    public StationTrial.Switches StationSwitches { get; set; } = StationTrial.Switches.Off;
    private IReadOnlyList<OpeningTown> openingTowns = [];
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
        // Review only unless a verified OF_HW_JOBS projection is explicitly requested.
        optionalSkillCatalog = OptionalJobCatalog.Load(Path.Combine(project, "data/jobs"));
        if (Environment.GetEnvironmentVariable("OF_CNJ_SPEC_OVERLAY") == "1") CnjSpecOverlay.Apply(catalog, Path.Combine(project, "data/jobs"));   // E27 rotation-CNJ lane overlay (data/jobs/spec-overlays), default off
        if (Environment.GetEnvironmentVariable("OF_E28_BLM_KIT") == "1" && !E28BlmKit.Apply(catalog, Path.Combine(project, "data/jobs"))) throw new InvalidDataException("Missing BLM kit");   // E28 kit-BLM hook
        if (Environment.GetEnvironmentVariable("OF_E28_WHM_KIT") == "1" && !E28WhmKit.Apply(catalog, Path.Combine(project, "data/jobs"))) throw new InvalidDataException("Missing WHM kit");   // E28 kit-WHM hook
        var hwJobs = PrepareHeavenswardJobs(project);
        var itemData = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        if (Environment.GetEnvironmentVariable("OF_DOH") == "1") catalog.AttachArtisans(project, itemData);
        var shopPath=Path.Combine(project,"data/original-client/items/shops.json");
        var gilShops=Environment.GetEnvironmentVariable("OF_NO_QUESTS")!="1" && File.Exists(shopPath)
            ? ShopCatalog.Load(shopPath, Path.Combine(project,"data/original-client/items/items.json")) : null;
        gilShops?.RegisterWeapons(itemData,catalog);
        T Read<T>(string relative) => JsonSerializer.Deserialize<T>(File.ReadAllText(Path.Combine(project, relative)), json)!;
        var routes = new[] { "config/dungeons/totorak-study.json", "config/dungeons/windcut-quarry.json", "config/dungeons/eight-party-drill.json" }
            .Select(Read<EncounterSet>).ToArray();
        encounters = new EncounterSettings(routes, Read<EncounterSet[]>("config/job-trials.json"), Read<EncounterSet[]>("config/story/battle-routes.json"),
            Read<EncounterSet[]>("config/travel/field-hunts.json"), catalog.NativeItems.Where(item => item.Slot != null).Select(item => item.AsEquipment()));
        var travel = new FieldTravel(Read<HuntingGround[]>("config/travel/fields.json"), Read<RideBook>("config/travel/mounts.json"),
            Path.Combine(project, "state/conversion-cache/field-hunts"), encounters.FieldRoutes, FieldFlight.Load(Path.Combine(project, "config/travel/flight.json")));
        territories = TerritoryCatalog.Load(project);
        if (housingHost is not null)
            Console.WriteLine(territories.RegisterMistFerry() ? "HOUSING 339 ferry and exits to 135 ready" :
                "HOUSING 339 refused: ferry or grounded return to 135 unavailable");
        if (openingOn)
        {
            var openingIssues = new List<string>();
            openingTowns = OpeningData.Load(project, openingIssues);
            foreach (var t in openingTowns)
                Console.WriteLine(territories.RegisterOpening(t.OpeningTerritory, t.CityTerritory)
                    ? $"OPENING territory {t.OpeningTerritory} ({t.City}, bg {t.Bg}) served as its own map: collision and markers of city {t.CityTerritory}, no exits; new-career start ({t.X:F2},{t.Y:F2},{t.Z:F2}) [INFERRED: {t.Source}]"
                    : $"OPENING territory {t.OpeningTerritory} ({t.City}) NOT registered: city {t.CityTerritory} is not a served town");
            foreach (var issue in openingIssues) Console.WriteLine("OPENING data: " + issue);
            Console.WriteLine($"OPENING switch on (OF_OPENING=1): {territories.OpeningCities.Count} opening territories; code only, never run live");
            if (OpeningNoExit) Console.WriteLine($"OPENING no-exit guard on ({OpeningNoExitSwitch}=1): duty registration and the `travel to` test aid are refused inside an opening territory (E26-duty rule, E26-fix switch)");
            openingExit?.Load(project, Console.WriteLine);     // E26-cutflags
        }
        if (roomWarpOn)     // E26-ranges part B
        {
            roomWarps = RoomWarpHost.Load(project);
            foreach (var issue in roomWarps.Issues) Console.WriteLine("ROOM WARP data: " + issue);
            Console.WriteLine($"ROOM WARP switch on ({RoomWarpHost.Switch}=1): {roomWarps.Records.Count} door records, quest conditions {(roomWarps.EnforceConditions ? "enforced for playable quests" : $"off ({RoomWarpHost.ConditionSwitch}=0)")}; INFERRED effect, code only, never run live");
        }
        Directory.CreateDirectory(a.StateDir);
        // The original-client route keeps its own save (never state/server-v31/careers.json).
        runs = new RunService(catalog, Path.Combine(a.StateDir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred)
        {
            // Owner 2026-12-08 (AGENTS.md): the Roguelike draft is cancelled; runs carry the original kit (level + job quests), no
            // offers and no automatic picks, for the player and the AI companions alike. OF_FIELD_DRAFT=1 restores the historical
            // draft for reference runs only.
            HeavenswardProfile = hwJobs,
            OriginalKitRuns = Environment.GetEnvironmentVariable("OF_FIELD_DRAFT") != "1"
        };
        Console.WriteLine($"RULES kit mode: {(runs.OriginalKitRuns ? "original kit (no draft)" : "historical draft (OF_FIELD_DRAFT=1)")}");
        Console.WriteLine($"RULES rotation mode: {(Environment.GetEnvironmentVariable("OF_SPEC_ROTATION") != "0" ? "spec rotations (data/jobs/spec-rotations)" : "E21 planner (OF_SPEC_ROTATION=0)")}");
        // events lane: quest log, aetherytes and shops. Needs the items lane (rewards and purchases use the TC inventory). OF_NO_QUESTS=1 leaves it out.
        var questData = Path.Combine(project, "data/original-client/quests/playable.json");
        var originalQuestData = questData;
        DutyBoss? garudaTrial=null;
        if (QuestTrialIds.Contains(66055) && DutyCombat && a.SpawnDataset &&
            new[]{"OF_DUTY","OF_DUTY_GARUDA_TRIAL","OF_SCENES_NEW"}.All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
            File.Exists(Path.Combine(project,"data/original-client/duties/cfc-58.json")) &&
            !File.Exists(Path.Combine(project,"data/original-client/spawns/1047.json")) &&
            territories.RegisterInstance(1047,"r1fa","呼嘯眼石塔群"))
        {
            try
            {
                var path58=Path.Combine(project,"data/original-client/spawns/encounters/1047.json");
                using var data58=JsonDocument.Parse(File.ReadAllBytes(path58));
                var candidate=DutyCatalog.GarudaCandidate(data58.RootElement);
                var arena=FieldTerritory.Load(territories.FieldMaps[1047],project,[],datasetPath:path58);
                if (arena.Spawns.Count(p=>p.BNpcNameId==1644 && candidate.RequiredSpawn==(p.InstanceId,p.BNpcBaseId))==1 &&
                    FieldTerritory.Stand(arena.Map.Collision,new Vector3(0.5065472f,-1.935848f,14.11057f)) is { } floor && Math.Abs(floor.Y+1.935848f)<1 && territories.RegisterGarudaStaging())
                    garudaTrial=candidate;
            }
            catch(Exception ex) when (ex is IOException or InvalidDataException or JsonException or KeyNotFoundException or InvalidOperationException or FormatException)
            { Say("GARUDA trial rejected: "+ex.Message); }
        }
        if (QuestTrialIds.Contains(66055)) Say(garudaTrial==null ? "GARUDA trial disabled" : $"GARUDA trial INFERRED {garudaTrial.RequiredSpawn}");
        DutyBoss? titanTrial=null;
        if (QuestTrialIds.Contains(66393) && DutyCombat && a.SpawnDataset &&
            new[]{"OF_DUTY","OF_DUTY_TITAN_TRIAL","OF_QUEST_EOBJ","OF_SCENES_NEW"}.All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
            File.Exists(Path.Combine(project,"data/original-client/duties/cfc-57.json")) &&
            !File.Exists(Path.Combine(project,"data/original-client/spawns/1046.json")) &&
            territories.RegisterInstance(1046,"s1fa","歐・葛莫羅火口神殿"))
        {
            try
            {
                var path57=Path.Combine(project,"data/original-client/spawns/encounters/1046.json");
                using var data57=JsonDocument.Parse(File.ReadAllBytes(path57));
                var candidate=DutyCatalog.TitanCandidate(data57.RootElement);
                var arena=FieldTerritory.Load(territories.FieldMaps[1046],project,[],datasetPath:path57);
                if (arena.Spawns.Count(p=>p.BNpcNameId==1801 && candidate.RequiredSpawn==(p.InstanceId,p.BNpcBaseId))==1 &&
                    FieldTerritory.Stand(arena.Map.Collision,new Vector3(0,0,24)) is { } floor && Math.Abs(floor.Y)<1)
                    titanTrial=candidate;
            }
            catch(Exception ex) when (ex is IOException or InvalidDataException or JsonException or KeyNotFoundException or InvalidOperationException or FormatException)
            { Say("TITAN trial rejected: "+ex.Message); }
        }
        if (QuestTrialIds.Contains(66393)) Say(titanTrial==null ? "TITAN trial disabled" : $"TITAN trial INFERRED {titanTrial.RequiredSpawn}");
        bool castrumTrial = QuestTrialIds.Contains(69409) && DutyCombat && a.SpawnDataset &&
            Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_CASTRUM_TRIAL")=="1" &&
            Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
            File.Exists(Path.Combine(project,"data/original-client/duties/cfc-15.json")) &&
            File.Exists(Path.Combine(project,"data/original-client/spawns/encounters/1043.json")) &&
            !File.Exists(Path.Combine(project,"data/original-client/spawns/1043.json")) &&
            territories.RegisterInstance(1043,"w1d4","Castrum");
        if (QuestTrialIds.Contains(69409)) Say(castrumTrial ? "Castrum trial: adapted three-placement clear, native terminal phase OPEN" : "Castrum trial disabled");
        bool vigilTrial = QuestTrialIds.Contains(66488) && DutyCombat && a.SpawnDataset &&
            Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_VIGIL_TRIAL")=="1" &&
            Environment.GetEnvironmentVariable("OF_SCENES_NEW")=="1" &&
            File.Exists(Path.Combine(project,"data/original-client/duties/cfc-11.json")) &&
            File.Exists(Path.Combine(project,"data/original-client/spawns/encounters/1042.json")) &&
            !File.Exists(Path.Combine(project,"data/original-client/spawns/1042.json")) &&
            territories.RegisterInstance(1042,"r1d1","Stone Vigil");
        if (QuestTrialIds.Contains(66488) && !vigilTrial) Say("QUEST TRIAL: 66488 disabled, check duty switches, encounter and r1d1 terrain");
        bool ifritTrial=QuestTrialIds.Contains(65879) && QuestBattlePrompt.IfritTrial && a.SpawnDataset &&
            territories.QuestBattleHost(65879,45,275,145)!=null && territories.IfritReturn(3,339,275)!=null &&
            territories.RegisterInstance(1045,"w1fa","Ifrit");
        if (QuestTrialIds.Contains(65879) && !ifritTrial) Say("QUEST TRIAL: 65879 disabled, check QB45, 146 destination and w1fa terrain");
        bool copperbellTrial=QuestTrialIds.Contains(66196) && DutyCombat && a.SpawnDataset &&
            Environment.GetEnvironmentVariable("OF_DUTY")=="1" && territories.QuestBattleHost(66196,44,274,130)!=null &&
            territories.RegisterInstance(1038,"w1d1","Copperbell Mines");
        if (QuestTrialIds.Contains(66196) && !copperbellTrial) Say("QUEST TRIAL: 66196 disabled, check duty combat, Ul'dah and w1d1 terrain");
        bool manorTrial = Environment.GetEnvironmentVariable("OF_DUTY")=="1" && DutyCombat && a.SpawnDataset && Environment.GetEnvironmentVariable("OF_DUTY_MANOR_TRIAL")=="1"
                && File.Exists(Path.Combine(project,"data/original-client/spawns/encounters/1040.json"))
                && !File.Exists(Path.Combine(project,"data/original-client/spawns/1040.json"))
                && territories.RegisterInstance(1040,"f1d2","靜語莊園");
        bool totoTrial=QuestTrialIds.Contains(66050) && RunService.TotoEnabled && a.SpawnDataset &&
            File.Exists(Path.Combine(project,"data/original-client/spawns/encounters/1039.json")) &&
            !File.Exists(Path.Combine(project,"data/original-client/spawns/1039.json")) &&
            territories.RegisterInstance(1039,"f1r1","Toto-Rak");
        bool tamTaraTrial=QuestTrialIds.Contains(66213) && DutyCombat && a.SpawnDataset &&
            Environment.GetEnvironmentVariable("OF_DUTY")=="1" && territories.RegisterInstance(1037,"f1d1","Tam-Tara Deepcroft");
        if (QuestTrialIds.Contains(66213) && !tamTaraTrial) Say("QUEST TRIAL: 66213 disabled, check duty combat and f1d1 terrain");
        bool sastashaTrial=QuestTrialIds.Contains(65781) && DutyCombat && a.SpawnDataset &&
            Environment.GetEnvironmentVariable("OF_DUTY")=="1" && territories.RegisterInstance(1036,"s1d1","Sastasha");
        if (QuestTrialIds.Contains(65781) && !sastashaTrial) Say("QUEST TRIAL: 65781 disabled, check duty combat and s1d1 terrain");
        bool brayTrial = QuestTrialIds.Contains(66368) && DutyCombat && a.SpawnDataset &&
            Environment.GetEnvironmentVariable("OF_DUTY")=="1" && Environment.GetEnvironmentVariable("OF_DUTY_BRAY_TRIAL")=="1" &&
            File.Exists(Path.Combine(project,"data/original-client/duties/cfc-8.json")) &&
            File.Exists(Path.Combine(project,"data/original-client/spawns/encounters/1041.json")) &&
            !File.Exists(Path.Combine(project,"data/original-client/spawns/1041.json")) &&
            territories.RegisterInstance(1041,"s1d2","布雷福洛克斯野營地");
        if (QuestTrialIds.Contains(66368) && !brayTrial) Say("QUEST TRIAL: 66368 disabled, check duty switches, encounter and s1d2 terrain");
        bool thunderTrial = PrepareThunder(project);
        bool moogleTrial = PrepareMoogleDuty(project);
        bool leviathanTrial = PrepareLeviathanDuty(project);
        if (QuestTrialIds.Contains(66897) && !leviathanTrial)
            Say("Quest 66897 disabled: check duty trial, 135, 281 and the admiral's room");
        bool archonTrial = PrepareArchon(project);
        if (QuestTrialIds.Contains(70057) && !archonTrial)
            Say("Quest 70057 requires its isolated combat, placement, terrain and return checks.");
        bool finaleTrial = QuestTrialIds.Contains(70058) && DutyCombat && a.SpawnDataset &&
            new[]{"OF_DUTY","OF_DUTY_PRAETORIUM_TRIAL","OF_DUTY_ULTIMA_TRIAL","OF_QB5061","OF_SCENES_NEW"}
                .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
            QuestTrial.FinaleFiles(path=>File.Exists(Path.Combine(project,"data/original-client",path))) &&
            territories.RegisterFinaleTrial();
        if (QuestTrialIds.Contains(70058) && !finaleTrial)
            Say("QUEST TRIAL: 70058 disabled, check both duty trials, instance datasets, staging terrain and 5061");
        bool escapeTrial = QuestTrialIds.Contains(66057) && Environment.GetEnvironmentVariable("OF_QB65")=="1" &&
            territories.RegisterEscapeStaging();
        if (QuestTrialIds.Contains(66057) && !escapeTrial) Say("QUEST TRIAL: 66057 disabled, check OF_QB65 and staging terrain");
        bool handoff = ArrHandoff.Ready(project, QuestTrialIds, a.SpawnDataset, StationSwitches,
            zone => territories.Map(zone)?.BgName, Say);
        if (QuestTrialIds.Count > 0) questData = QuestTrial.Resolve(originalQuestData, project, a.StateDir,
            // Offline directors cannot substitute for verified live encounters.
            QuestTrialIds.Where(id=>(id<67116 || id>67119) && id!=65611 && id!=65620 && id!=65624 && id!=65899 && id!=70127 && id!=65905 && id!=65902 &&
                (!ArrHandoff.Contains(id) || handoff) && (id!=66337 || manorTrial) && (id!=66050 || totoTrial) && (id!=69398 || territories.QuestBattleHost(id,13,232,153)!=null) &&
                (id!=66318 || territories.QuestBattleHost(id,58,306,146)!=null) &&
                (id!=66260 || territories.QuestBattleHost(id,57,303,152)!=null) && (CompanyRescue.For(id) is not {} rescue ||
                    territories.QuestBattleHost(id,rescue.Battle,rescue.Arena,rescue.Zone)!=null) && (id!=65879 || ifritTrial) && (id!=66196 || copperbellTrial) && (id!=66213 || tamTaraTrial) && (id!=65781 || sastashaTrial) && (id!=69421 || thunderTrial) && (id!=66897 || leviathanTrial) && (id!=70057 || archonTrial) && (id!=70058 || finaleTrial) && (id!=69409 || castrumTrial) && (id!=66057 || escapeTrial) && (id!=66055 || garudaTrial!=null) && (id!=66488 || vigilTrial) && (id!=66368 || brayTrial) && (id!=66393 || titanTrial!=null)).ToArray(), Console.WriteLine);   // E26-testplay (INFERRED trial quests)
        string? supplyDataset = null;
        bool expansionFields = false;
        Func<int,int,int,int,bool>? watchesWild = null;
        if (Environment.GetEnvironmentVariable("OF_NO_QUESTS") != "1" && File.Exists(questData))
        {
            quests = questData == originalQuestData ? QuestCatalog.Load(questData) : QuestCatalog.LoadTrial(questData, originalQuestData);
            if (handoff && !ArrHandoff.Complete(quests))
            {
                Say("ARR handoff disabled: incomplete trial catalogue");
                quests = QuestCatalog.Load(originalQuestData);
                handoff = false;
            }
            if (a.SpawnDataset && ExpansionQuestTrials.RequestsSupply(Environment.GetEnvironmentVariable("OF_EXPANSION_QUEST_TRIAL")) &&
                territories.FieldMaps.TryGetValue(397,out var supplyMap) && FieldWorlds.ReviewedSupplyDataset(project) is {} source)
            {
                try
                {
                    var sites = FieldTerritory.ReadDatasetSpawns(supplyMap,source,new Dictionary<int,EnemyDefinition>(),[]);
                    if (sites.Count==14 && sites.All(s=>FieldWorlds.SupplySite(s.InstanceId))) supplyDataset=source;
                }
                catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException or InvalidDataException)
                { Say("EXPANSION QUEST 67121 disabled: " + e.GetType().Name); }
            }
            var expansion = ExpansionQuestBridge.Attach(quests, project, zone => territories.Map(zone) != null, Say, itemData,
                supplyDataset!=null);
            if (expansion.Catalog.Find(67121)?.IsTrial!=true) supplyDataset=null;
            var unlock = UnlockRouteBridge.Attach(expansion.Catalog, project, zone => territories.Map(zone) != null, Say, itemData);
            var artisan = ArtisanRouteGate.Attach(unlock.Catalog, catalog.Artisans, project, territories, Say);
            jobEvents = JobEventBridge.Attach(artisan.Catalog, project, zone => territories.Map(zone) != null,
                Say, itemData, runs, Career, () => territory, StudyPlayerFeet,
                () => RoomWarpNow() is { InDuty: false, DeathReturning: false, Mounted: false, ZonePending: false },
                () => RoomWarpNow().InCombat,
                id => fields.QuestMonsters(CharacterId).Any(m => m.Id == id && m.State == "Dead"));
            var batch = MsqBatchCatalog.Attach(jobEvents.Catalog, project, zone => territories.Map(zone) != null, itemData, Say);
            // The batch includes quest-based currents. The verified table only projects
            // paid completions. It does not authorize travel or create player records.
            expansionFields = a.SpawnDataset && batch.Routes.Count != 0;
            if (batch.Routes.Count != 0) runs.AttachFlightProgress(project, Say);
            var hwRoutes=HwJobRoutes.Attach(batch.Catalog,project,hwJobs,zone=>territories.Map(zone)!=null,Say);
            quests = hwRoutes?.Catalog ?? batch.Catalog;
            runs.AttachQuests(quests, gilShops ?? throw new FileNotFoundException("Missing shop data",shopPath));
            bool disguiseTrial = quests.Find(66110)?.IsTrial == true;
            if (disguiseTrial) runs.EnableDisguiseTrial();
            IEnumerable<string> HandoffCorpses() =>
                fields.QuestMonsters(CharacterId).Where(m => m.State == "Dead").Select(m => m.Id);
            questHost = new QuestHost(runs, Op, Say, desired => fields.SetQuestSpawns(CharacterId, desired, originalClientEventEnemies: true))
            {
                MarketTrial = handoff, MarketCorpses = handoff ? HandoffCorpses : null,
                CrateTrial = handoff,
                InterceptTrial = handoff, InterceptCorpses = handoff ? HandoffCorpses : null,
                CrossroadsTrial = handoff, CrossroadsCorpses = handoff ? HandoffCorpses : null,
                OathTrial = handoff,
                Search65956Trial = handoff,
                ForkTrial = handoff, ForkCorpses = handoff ? HandoffCorpses : null,
                BanquetTrial = handoff,
                JobEvents = jobEvents,
                HwJobs = hwRoutes==null ? null : new HwJobBridge(hwRoutes,runs,Op,zone=>territories.Map(zone)!=null,
                    () => (territory, !CanChangeHeavenswardWeapon() ? null :
                        StudyPlayerFeet() ?? (!fields.Present(CharacterId) && territories.Maps.ContainsKey(territory) ? townFeet : null))),
                Batch = batch.Routes.Count == 0 ? null : new MsqBatchBridge(batch, zone => territories.Map(zone) != null,
                    () => (territory, !clientReady || InDuty || deathReturning || fields.InCombat(CharacterId) ||
                        !fields.RubySiteReady(CharacterId)
                        ? null : StudyPlayerFeet() ?? (!fields.Present(CharacterId) && territories.Maps.ContainsKey(territory) ? townFeet : null)),
                    PrepareMsqTravel),
                ExpansionPatrol = quests.Find(67128)?.IsTrial==true,
                ArtisanHandIns = artisan.CreateHandIns(runs, () => CharacterId, () => territory,
                    () => StudyPlayerFeet() ?? (!fields.Present(CharacterId) && territories.Maps.ContainsKey(territory) ? townFeet : null),
                    () => tick,
                    () => !fields.Present(CharacterId) ? (float)townFacing :
                        fields.View(Career(), tick) is { } v ? (float)v.Self.Facing : null),
                ExpansionEmote = (emote, target) =>
                {
                    var feet = StudyPlayerFeet() ?? (!fields.Present(CharacterId) && territories.Maps.ContainsKey(territory) ? townFeet : null);
                    return expansion.EmoteTarget(emote, target, territory, feet, () => runs.GetQuestSnapshot(Op("quest-sync")));
                },
                ExpansionGate = (q, action, m) =>
                {
                    if (!expansion.Contains(q) && !unlock.Contains(q) && !artisan.Contains(q)) return true;
                    var feet = StudyPlayerFeet() ?? (!fields.Present(CharacterId) && territories.Maps.ContainsKey(territory) ? townFeet : null);
                    QuestSnapshot Snapshot() => runs.GetQuestSnapshot(Op("quest-sync"));
                    return (!expansion.Contains(q) || expansion.Allow(q, action, m, territory, feet, Snapshot)) &&
                           (!unlock.Contains(q) || unlock.Allow(q, action, m, territory, feet, Snapshot)) &&
                           (!artisan.Contains(q) || artisan.Allow(q, action, m, territory, feet, Snapshot));
                },
                OreTrial = quests.Find(65843)?.IsTrial == true,
                StoneTrial = quests.Find(66039)?.IsTrial == true,
                RecoveryTrial = quests.Find(66154)?.IsTrial == true,
                CompanyTrial = new[]{66216,66217,66218}.Any(id=>quests.Find(id)?.IsTrial==true),
                SpeechTrial = quests.Find(66047)?.IsTrial==true,
                IfritTrial = ifritTrial && quests.Find(65879)?.IsTrial==true,
                DisguiseTrial = disguiseTrial,
                SylphLetterTrial = quests.Find(66280)?.IsTrial==true && quests.Find(66282)?.IsTrial==true,
                TownPosition = ()=>!fields.Present(CharacterId) && territories.Maps.ContainsKey(territory) ? townFeet : null,
                InquiryTrial = quests.Find(66883)?.IsTrial==true,
                ScholarTrial = quests.Find(65618)?.IsTrial==true,
                TraitorTrial = quests.Find(65605)?.IsTrial==true,
                CouncilTrial = quests.Find(65614)?.IsTrial==true,
                ScribeTrial = quests.Find(65588)?.IsTrial==true,
                UniformsTrial = quests.Find(66996)?.IsTrial==true,
                RecruitmentTrial = quests.Find(66993)?.IsTrial==true,
                UnrestTrial = quests.Find(66979)?.IsTrial==true,
                GatesTrial = quests.Find(66895)?.IsTrial==true,
                GatesCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                ScoutsTrial = quests.Find(66894)?.IsTrial==true,
                ScoutsCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                StrikeTrial = quests.Find(65610)?.IsTrial==true,
                StrikeCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                HarriersTrial = quests.Find(65613)?.IsTrial==true,
                HarriersCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                FourthTrial = quests.Find(65589)?.IsTrial==true,
                FourthCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                FrostTrial = quests.Find(66995)?.IsTrial==true,
                FrostCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                UprisingTrial = quests.Find(69419)?.IsTrial==true,
                UprisingCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                CaravanTrial = quests.Find(66888)?.IsTrial==true,
                CaravanCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                CrystalTheftTrial = quests.Find(66882)?.IsTrial==true,
                CrystalTheftCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                WhiteTrailTrial = quests.Find(66728)?.IsTrial==true,
                WhiteTrailCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                ChaseTrial = quests.Find(69410)?.IsTrial==true,
                ChaseCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead" && m.BNpcNameId==687).Select(m=>m.Id),
                JoinTrial = quests.Find(66335)?.IsTrial==true,
                JoinCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead" && m.BNpcNameId==207).Select(m=>m.Id),
                ManorTrial = manorTrial && quests.Find(66337)?.IsTrial==true,
                ManorOutsideDuty = ()=>dutyHost?.Active==null && !fields.InInstance(CharacterId),
                TotoTrial = totoTrial && quests.Find(66050)?.IsTrial==true,
                TotoOutsideDuty = ()=>dutyHost?.Active==null && !fields.InInstance(CharacterId),
                AmbushTrial = quests.Find(66311)?.IsTrial==true && quests.Find(66314)?.IsTrial==true,
                AmbushCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead" && m.BNpcNameId is 2001 or 1984).Select(m=>m.Id),
                PursuitTrial = quests.Find(69398)?.IsTrial == true,
                PursuitCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead" && m.BNpcNameId==59).Select(m=>m.Id),
                FloatingTrial = quests.Find(66322)?.IsTrial==true && quests.Find(66323)?.IsTrial==true,
                FloatingCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead" && m.BNpcNameId==1985).Select(m=>m.Id),
                WilredTrial = quests.Find(66318)?.IsTrial==true,
                ClaxioTrial = quests.Find(66260)?.IsTrial == true,
                SurveyTrial = quests.Find(66274)?.IsTrial == true,
                SurveyCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                SupplyTrial = quests.Find(66255)?.IsTrial == true,
                SupplyCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead").Select(m=>m.Id),
                MushroomTrial = quests.Find(69394)?.IsTrial == true,
                WineDeath = (id,name,key)=>fields.KillEvents.Any(k=>k.TerritoryId==139 &&
                    k.MonsterId==id && k.BNpcNameId==name && key==id+"-"+k.Generation),
                MushroomDeath = (id,name,key)=>fields.KillEvents.Any(k=>k.TerritoryId==152 &&
                    k.MonsterId==id && k.BNpcNameId==name && key==id+"-"+k.Generation),
                ContactTrial = quests.Find(66251)?.IsTrial == true,
                BeaconTrial = quests.Find(66292)?.IsTrial == true,
                BeaconCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead" && m.BNpcNameId==1997).Select(m=>m.Id),
                AntelopeDeath = (id,name,key)=>fields.KillEvents.Any(k=>k.TerritoryId==153 &&
                    k.MonsterId==id && k.BNpcNameId==name && key==id+"-"+k.Generation),
                MilkrootTrial = quests.Find(66246)?.IsTrial == true,
                MilkrootCorpses = ()=>fields.QuestMonsters(CharacterId).Where(m=>m.State=="Dead" && m.BNpcNameId==33).Select(m=>m.Id),
                CampRescueTrial = quests.Find(66157)?.IsTrial == true,
                LeafletTrial = quests.Find(66158)?.IsTrial == true,
                BurialTrial = quests.Find(66156)?.IsTrial == true,
                OreActors = ()=>fields.QuestMonsters(CharacterId).Select(m=>m.Id),
                ShipPartsTrial = quests.Find(65951)?.ShipParts == true,
                ShipPartActors = ()=>fields.QuestMonsters(CharacterId).Select(m=>m.Id),
                LimsaRescueTrial = quests.Find(66002)?.IsTrial == true,
                LimsaBetrayalTrial = quests.Find(66005)?.IsTrial == true
            };
            if (quests.Find(66043)?.IsTrial==true || quests.Find(66064)?.IsTrial==true || quests.Find(66082)?.IsTrial==true) roomWarps?.AttachEnvoy(runs);
            questHost.CurrentTerritory = () => territory;
            questHost.FieldPosition = StudyPlayerFeet;
            bool lighthouse=quests.Find(65939)?.IsTrial==true;
            if (quests.Find(65917)?.IsTrial==true || lighthouse)
                questHost.AttachNest(project,()=>fields.QuestMonsters(CharacterId).Select(m=>m.Id),lighthouse);
            e27Shops = E27ShopsWire.Attach(project, runs, Op, Say);   // E27 wire-shops (null unless OF_SHOP_BUYBACK_VALIDATE=1)
            if (TreasureHuntHost.SwitchOn) treasureHunt = TreasureHuntHost.Load(project, q => { try { return runs.ReadCompletedQuests(Owner, CharacterId).Contains(q); } catch (RuleException) { return false; } });   // E27 c5-sys-treasure-hunt: inventory delegates stay unbound (decipher refused, OPEN)
            e27Tribes = E27.BeastTribeHost.Attach(project, Say);   // E27 c5-sys-beast-tribes: null unless OF_TRIBE=1
            if (StationSwitches.Any)     // E26-stations
            {
                if (StationSwitches.BattleMode == StationTrial.BattleInstance) qbInstance = QuestBattleInstanceAttach(project);     // E27 quest-battle
                var station = new StationTrial(StationSwitches, quests, runs, Op, Say) { Instance = qbInstance };
                questHost.StationEventEnemies = station.EventEnemies;
                if (station.BattleMode is not null) { questHost.StationBattleEnter = station.BattleEnter; questHost.StationBattleCheck = station.BattleCheck; }   // E28: + battle-check
                if (QuestBattlePrompt.On || Environment.GetEnvironmentVariable(QuestBattlePrompt.Switch) == "1")     // E28 qb-entry-ct9003
                    Console.WriteLine($"QB PROMPT {QuestBattlePrompt.Switch}=1: capability quest-battle {(QuestBattlePrompt.On ? "served" : "not served (needs OF_QUEST_BATTLE=instance + OF_DUTY=1)")}; "
                        + $"served quests [{string.Join(",", quests.Battles.ServedQuests())}]; battle-check answered; INFERRED reply carrier on the front, never run live");
                Console.WriteLine($"STATION TRIAL switches on: {StationSwitches.Describe()}; engineering trial, never run live (no quest battle is served: prompt = refused, aid-win = TEST AID win without a fight)");
            }
            if (introOn)
            {
                var introIssues = new List<string>();
                var introTable = IntroTourTable.Load(project, introIssues, acnTrial: quests.Find(65645)?.IsTrial == true);
                runs.AttachIntroTour(introTable);
                foreach (var issue in introIssues) Console.WriteLine("INTRO data: " + issue);
                Console.WriteLine($"INTRO switch on ({IntroTourTable.Switch}=1): {introTable.Quests.Count} quests with per-ToDo rules: {string.Join(",", introTable.Quests.Keys.Order())}; code only, never run live");
            }
            if (rangeOn)     // E26-ranges part A
            {
                var rangeIssues = new List<string>();
                var rangeTable = QuestRangeTable.Load(project, rangeIssues);
                runs.AttachQuestRange(rangeTable);
                foreach (var issue in rangeIssues) Console.WriteLine("RANGE data: " + issue);
                Console.WriteLine($"RANGE switch on ({QuestRangeTable.Switch}=1): {rangeTable.Rows.Count} range rows, {rangeTable.Rows.Count(r => r.ServerEffect == "set-counter")} with the trial counter effect (INFERRED); code only, never run live");
            }
        }
        // E23 OF_QUEST_LOCK_INTERIM (改編, default on): gate quests not playable on this route count as done; list in evidence/jobs/quest-lock-interim.json
        {
            var interim = runs.QuestLockInterimList();
            Console.WriteLine(runs.QuestLockInterim
                ? $"QUEST LOCK interim (OF_QUEST_LOCK_INTERIM, adaptation): {interim.Count} gate quests not playable on this route count as done: {string.Join(",", interim.Select(q => q.QuestId))}"
                : "QUEST LOCK interim off (OF_QUEST_LOCK_INTERIM=0): every gate quest must be completed");
        }
        // items lane: TC items/starter gear/loot relations. OF_INV_TEST_KIT=1 = test aid (level-1 pieces in the armoury of NEW inventories); OF_NO_LOOT=1 = no kill loot.
        runs.AttachItems(itemData, StarterData.Load(project),
            Environment.GetEnvironmentVariable("OF_NO_LOOT") == "1" ? null : LootTable.Load(Path.Combine(project, "data/original-client/items/loot.json"), itemData),
            testKit: Environment.GetEnvironmentVariable("OF_INV_TEST_KIT") == "1");
        inventory = new InventoryHost(runs, Op, Say);
        runs.OriginalSoulCrystals = Environment.GetEnvironmentVariable("OF_SOUL_CRYSTALS") == "1"
            && Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0";
        if (runs.OriginalSoulCrystals) inventory.SoulChange = ChangeSoulCrystal;
        if (hwJobs != null) inventory.HeavenswardWeapon = ChangeHeavenswardWeapon;
        if (Environment.GetEnvironmentVariable(E27.CraftingWireHost.Switch) == "1") craftHost = new E27.CraftingWireHost(true, E27.CraftingRunsPort.TryAttach(runs, project, Say), Op, Say);
        if (Environment.GetEnvironmentVariable("OF_ADAPT_MAIL") == "1") mailHost = new MailHost(runs, Op, Say, absorbStore: Environment.GetEnvironmentVariable("OF_ADAPT_MAIL_STORE") == "1");   // adapt-mail HOOK
        if (E27.RepairMateriaHost.SwitchOn)
            e27Repair = E27.RepairMateriaRunsAdapter.Attach(runs, project, Owner, () => CharacterId, RoomWarpNow, Say, () => ApplyPlayerStats(tick));
        // store lane: data/original-client/store/catalogue.json (+ unlock-items.json). OF_STORE=1 only (default off)
        var storeData = Path.Combine(project, "data/original-client/store/catalogue.json");
        if (Environment.GetEnvironmentVariable("OF_STORE") == "1" && File.Exists(storeData))
        {
            runs.AttachStore(StoreCatalog.Load(storeData));
            storeHost = new StoreHost(runs, Op, Say);
            Console.WriteLine($"STORE attached (OF_STORE=1): {runs.StoreCatalogue!.Items.Count} products, {runs.StoreCatalogue.UnlockItems.Count} unlock items; code only, never run live");
        }
        gatherHost = E27.GatheringWireHost.TryAttach(runs, Op, Say, () => territory, () => Career().SelectedJobId, project);   // E27 wire-gathering (null unless OF_GATHER=1)
        estateHost = EstateHost.Attach(runs, project, Op, RoomWarpNow);
        marketHost = E27AdaptMarketHost.Attach(runs, project, Op, Say);   // E27 adapt-market (改編): null unless OF_E27_MARKET=1
        if (Environment.GetEnvironmentVariable("OF_CLASS_CHANGE") != "0") inventory.ClassChange = ChangeClassByWeapon;   // E21 scope E
        // Switching back to a combat weapon must remain possible after disabling new artisan enrollment.
        inventory.ArtisanWindow = () => inventory.ClassChange != null && !fields.Present(CharacterId) &&
            RoomWarpNow() is { InCombat: false, InDuty: false, DeathReturning: false, Mounted: false, ZonePending: false };
        inventory.ArtisanChanged = outcome =>
        {
            Emit(new { type = "class-change", jobId = outcome.Job, level = outcome.Level });
            EmitEntered("zone");
        };
        e27Chocobo = E27.ChocoboCompanion.Attach(project, Console.WriteLine);   // E27 chocobo companion: null unless OF_E27_CHOCOBO_COMPANION=1
        // travel lane (E14 merge): data/original-client/travel (aetherytes, zone lines, mounts, territories, flight). OF_NO_TRAVEL=1 leaves it out.
        var travelData = Path.Combine(project, "data/original-client/travel");
        if (Environment.GetEnvironmentVariable("OF_NO_TRAVEL") != "1" && File.Exists(Path.Combine(travelData, "zone-lines.json")))
        {
            var travelCatalog = TravelCatalog.Load(travelData);
            SaucerFlightRoutes.Attach(travelCatalog, territories, travelData, Say);
            // E17: flight data (data/original-client/travel/flight-e17.json): canFly and the flying-condition quest of each Mount row from the exe-read
            // lane-flight data, and the flight milestones. E19 world task 5 (implementation_choice, the owner measured flight in 141): DEFAULT ON like the
            // front (flight_front.on); OF_FLIGHT=0 leaves the catalog untouched (unless OF_DIVE=1).
            var flightData = Path.Combine(travelData, "flight-e17.json");
            if ((Environment.GetEnvironmentVariable("OF_FLIGHT") != "0" || Environment.GetEnvironmentVariable("OF_DIVE") == "1") && File.Exists(flightData))
            {
                travelCatalog = travelCatalog.WithFlight(FlightData.Load(flightData));
                Console.WriteLine($"FLIGHT data attached (OF_FLIGHT/OF_DIVE): {travelCatalog.Flight!.Mounts.Count} mount rows, {travelCatalog.Flight.Sets.Count} sets, milestones {string.Join(",", travelCatalog.Flight.Milestones.Select(kv => $"set {kv.Key}->quest {kv.Value}"))}; code only, never run live");
            }
            travelCatalog = travelCatalog.WithChapterAetherytes(travelData, (zone, bg, popId, point, facing) =>
                territories.Map(zone) is { Kind: "town" or "field" } map && map.BgName == bg &&
                map.Pops.TryGetValue(popId, out var pop) && pop.InstanceId == popId &&
                Vector3.Distance(pop.Position, new Vector3((float)point[0], (float)point[1], (float)point[2])) <= .002f &&
                Math.Abs(Math.IEEERemainder(pop.Facing - facing, Math.Tau)) <= .0001, Say);
            // Keep terrain lazy. Check the exact requested landing before authorizing
            // a charge, a return, or a free shard transfer, not every map at startup.
            runs.ChapterLandingReady = aether =>
                territories.Map(aether.Territory) is { Kind: "town" or "field" } map &&
                aether.Arrival is { Length: 3 } p && ExactLanding(map,p[0],p[1],p[2]) != null;
            runs.AttachTravel(travelCatalog);
            travelHost = new TravelHost(runs, Op, Say, () => (territory, !deathReturning && fields.Present(CharacterId) && fields.InCombat(CharacterId), false), () => InDuty,
                openingOn ? t => territories.Maps.TryGetValue(t, out var om) && om.Kind == "opening" : null) {
                ChapterCatalog = travelCatalog,
                ChapterFeet = () => !clientReady || deathReturning || RoomWarpNow().ZonePending ? null :
                    StudyPlayerFeet() ?? (!fields.Present(CharacterId) && territories.Maps.ContainsKey(territory) ? townFeet : null),
                WaterActor=()=>fields.View(Career(),tick)?.Self is {} self ? (self.Id,self.Movement) : null,
                RubyWater=(op,mode,release)=>
                    !clientReady || deathReturning ? TravelOutcome.No("water","ruby-water-unavailable") : fields.RubyWater(op,mode,release) };   // E26-opening: no way out of an opening territory but the quest move
            e27Teleport = E27.TeleportWire.Attach(travelCatalog, Console.WriteLine);   // E27 wire-teleport: null unless OF_E27_TELEPORT=1
        }
        // E16 (lane-duty merge, opt-in OF_DUTY=1): instanced duties (data/original-client/duties). Not attached by default.
        var dutyData = Path.Combine(project, "data/original-client/duties");
        if (Environment.GetEnvironmentVariable("OF_DUTY") == "1" && File.Exists(Path.Combine(dutyData, "index.json")))
        {
            bool finaleEnabled=finaleTrial && quests?.Find(70058)?.IsTrial==true;
            var loadedDuties = DutyCatalog.Load(dutyData,manorTrial,brayTrial,titanTrial,vigilTrial,garudaTrial,
                castrumTrial && quests?.Find(69409)?.IsTrial==true,finaleEnabled,finaleEnabled,quests?.Find(65781)?.IsTrial==true,
                tamTaraTrial && quests?.Find(66213)?.IsTrial==true,
                copperbellTrial && quests?.Find(66196)?.IsTrial==true,
                ifritTrial && quests?.Find(65879)?.IsTrial==true, totoTrial && quests?.Find(66050)?.IsTrial==true,
                thunderCombat:thunderTrial && quests?.Find(69421)?.IsTrial==true,
                moogleCombat:moogleTrial && quests?.Find(66726) is {} moogle && QuestRules.MoogleDutyReady(moogle),
                leviathanCombat:leviathanTrial && quests?.Find(66897) is {} leviathan && QuestRules.LeviathanDutyReady(leviathan));
            if (DutyCombat) loadedDuties = loadedDuties.BindFieldFinals(dutyData, Console.WriteLine);
            dutyHost = new DutyHost(loadedDuties, runs, Op, Say, DutyWho) { ClearExp = DutyHost.LoadClearExp(dutyData) };
            if (inventory is not null)
                dutyHost.CofferGrant = (item, key) =>
                {
                    var (ok, reason, msg) = inventory.OnCofferItem(item, key);
                    if (msg is not null) Emit(msg);
                    Console.WriteLine($"DUTY coffer item {item} -> inventory lane {(ok ? "granted" : "refused " + reason)} (key {key})");
                    // A retry keeps the same item in its chest. Mailing it too would grant it twice.
                    if (!ok && reason == "bag-full" && !DutySession.RetryCoffer(reason) &&
                        mailHost is not null && Environment.GetEnvironmentVariable("OF_ADAPT_MAIL_COMPANION") == "1" &&
                        dutyHost?.Active is { } mailDs) Emit(mailHost.CofferOverflow(mailDs.Duty.Cfc, mailDs.Duty.Name, key + "@" + DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(), item));   // adapt-mail HOOK (instance ids restart per session: the time keeps the persisted key unique)
                    return (ok, reason);
                };
            if (storeHost is not null && Environment.GetEnvironmentVariable("OF_STORE_CURRENCY") == "1")
                dutyHost.StoreClear = (d, first, key) => { if (storeHost.OnDutyClear(null, d.TotalPlayers, d.LevelSync > 0 ? d.LevelSync : d.LevelRequired, d.Cfc, key) is { } crystals) Emit(crystals); };
            dutyHost.IsArtisan = () => ArtisanCatalog.IsClass(Career().SelectedJobId);
            dutyHost.InQuestBattle = () => qbInstance?.Current != null || fields.InQuestBattle(CharacterId);
            difficultyHost = DutyDifficultyHost.Attach(dutyData, dutyHost, runs, Owner, () => CharacterId, Say);
            if (dutyHost.EquipmentSyncLimit is { } limitOf)
                foreach (var limit in loadedDuties.Duties.Values.Select(limitOf).Where(n => n > 0).Distinct())
                    if (ItemLevelSync.Create(itemData, limit) is { } ceiling) dutyItemCaps[limit] = ceiling;
            expansionDuties = ExpansionDutyHost.Attach(project, dutyHost.Catalog, Console.WriteLine,
                key=>territories.PrivateDutyTerrain(key.Cfc,key.Territory)!=null);
            if (openingOn && OpeningNoExit) dutyHost.InOpening = () => IsOpeningTerritory(territory);   // E26-duty, behind OF_OPENING_NO_EXIT=1 (E26-fix): no duty registration from an opening territory
            Console.WriteLine($"DUTY attached (OF_DUTY=1): {dutyHost.Catalog.Duties.Count} duties; code only, never run live");
        }
        // E5: the labelled original-client spawn dataset (docs/original-client-spawns.md) for 140/141/145; other territories and the
        // old Godot-facing servers keep the conversion-cache spawns.json. --conversion-spawns restores the old source here too.
        // E24 duty combat world (duty-instance-map-v1, OF_DUTY=1; OF_DUTY_COMBAT=0 returns to the E16 hold): each duty territory with a labelled
        // encounter dataset (data/original-client/spawns/encounters/<territory>.json, BNpcName-bound, legacy_layout_candidate tier) and a baked pack
        // is served as a private instance map
        if (dutyHost is not null && DutyCombat)
            foreach (var d in dutyHost.Catalog.Duties.Values)
            {
                var enc = Path.Combine(project, "data/original-client/spawns/encounters", $"{d.Territory}.json");
                if (!File.Exists(enc)) continue;
                try
                {
                    using var ed = JsonDocument.Parse(File.ReadAllBytes(enc));
                    var t = ed.RootElement.GetProperty("territory");
                    if (territories.RegisterInstance(d.Territory, t.GetProperty("bg").GetString()!, d.Name))
                        Console.WriteLine($"DUTY combat world: {d.Territory} {t.GetProperty("bg").GetString()} for cfc {d.Cfc} {d.Name} (encounters/{d.Territory}.json)");
                }
                catch (Exception error) when (error is JsonException or KeyNotFoundException or InvalidOperationException) { Say($"duty combat world {d.Territory}: {error.Message}"); }
            }
        if (DutyCombat && dutyHost!=null && quests?.Find(70058)?.IsTrial==true &&
            territories.RegisterFinaleTrial())
            dutyHost.FinaleLanding=(seq,cfc,source)=>
            {
                if (territories.FinaleReturn(seq,cfc,source) is not {} target) return null;
                var point=target.Pop.Position;
                return (target.Territory,point.X,point.Y,point.Z,target.Pop.Facing);
            };
        if (questHost?.Batch is {} fieldBatch) watchesWild = fieldBatch.WatchesWild;
        Func<int, string?>? dataset = a.SpawnDataset
            ? id => id==397 && supplyDataset!=null ? supplyDataset :
                File.Exists(Path.Combine(project, "data/original-client/spawns", $"{id}.json")) ? Path.Combine(project, "data/original-client/spawns", $"{id}.json")   // E8: every dataset territory (16 ARR field maps)
                : territories.FieldMaps.TryGetValue(id, out var im) && im.Kind == "instance" && File.Exists(Path.Combine(project, "data/original-client/spawns/encounters", $"{id}.json"))
                    ? Path.Combine(project, "data/original-client/spawns/encounters", $"{id}.json") : null   // E24: duty instance maps
            : null;
        string? fixedSeed=Environment.GetEnvironmentVariable("OF_FIELD_NONCE");
        if (string.IsNullOrEmpty(fixedSeed))
            fixedSeed=Path.GetFileName(a.StateDir).StartsWith("of-selftest-", StringComparison.Ordinal) ? SelfTestNonce : null;
        fields = new FieldWorlds(territories, runs, catalog, travel, encounters.Equipment, encounters.FieldRoutes, dataset, expansionFields)
        {
            ClientLoadingHold = false,
            WatchesWild = watchesWild,
            ExperienceBonusPercent = FoodExperienceBonus,
            NaturalRegen = Environment.GetEnvironmentVariable("OF_NATURAL_REGEN") != "0",
            OriginalCastMovement = Environment.GetEnvironmentVariable("OF_MOVING_HARDCAST") != "1",
            SpecRotations = Environment.GetEnvironmentVariable("OF_SPEC_ROTATION") != "0",   // E22: data-driven rotations (data/jobs/spec-rotations); OF_SPEC_ROTATION=0 returns to the E21 planner   // owner 2026-12-08: original (no 45 % moving hardcast)          // E20 owner item 7
            OutputParity = Environment.GetEnvironmentVariable("OF_CLASS_PARITY") == "1" ? FieldOutputParity.Load(project) : null,   // E21 CNJ x1.25 pacing factor: OFF since owner 2026-12-08 (no invented multipliers); OF_CLASS_PARITY=1 restores it for reference runs
            HumanAwaitsReturn = Environment.GetEnvironmentVariable("OF_DEATH_RETURN") != "0",      // E20 owner item 8   // E20: ItemFood.EXPBonusPercent while 進食 is active
            LegacyFieldLoot = false,            // E14 task 2: kill loot only through the TC client inventory (InventoryHost), no Career.Inventory copy
            // implementation_choice (E6, owner direction 2026-12-06: recruited allies must visibly help): field-companion-hold-v1
            // opens at the player's cast START on this route (FieldWorlds.CompanionOpenOnPlayerCast). With the landing rule the first
            // Blizzard killed level 1-10 monsters before any ally acted (self-test: MRD 0 actions); with no hold at all the allies
            // killed everything before the player's cast landed (player 0 hits, no element state).
            CompanionOpenOnPlayerCast = true,
            CompanionFormation = true,          // FieldWorlds.CompanionFormationRule (E6 implementation_choice)
            EngageSameGround = true,            // E7: notice/auto-engage only within 6 m height and line of sight (run e6b stall)
            AutoAttacks = a.AutoAttacks,        // E8 item 3: CombatWorld.AutoAttacks (physical allies swing; implementation_choice)
            LevelHealth = a.LevelHp ? LoadLevelHealth(project, OriginalStats) : null,  // E8 item 2: data/original-client/level-health.json
            // Fixed scenarios must be deterministic without reusing an operation
            // ID after returning to a territory. A normal host still uses GUIDs.
            NonceSource = fixedSeed is null ? null : VisitSequence(fixedSeed)
        };
        if (questHost != null && quests?.Find(66726)?.IsTrial == true && QuestRules.MoogleEnabled &&
            territories.Map(133) != null && territories.FieldMaps.TryGetValue(152, out var escortArea) &&
            escortArea.BgName == "f1f2")
            questHost.AttachMoogleEscort(fields.BeginMoogleEscort, fields.MoogleEscortStatus, fields.EndMoogleEscort);
        AttachThunderCombat(project);
        AttachMoogleDuty(project);
        AttachLeviathanDuty(project);
        if (dutyHost is not null && DutyCombat)
        {
            // Inspect the static placements. Later phases need not be alive at registration.
            // A listed duty with no playable map must never strand a character in an empty instance.
            var verified = new HashSet<DutyDef>();
            foreach (var d in dutyHost.Catalog.Duties.Values.Where(d => fields.IsField(d.Territory)))
            {
                if (d.Cfc == 72)
                {
                    if (VerifyLeviathanField(d)) verified.Add(d);
                    continue;
                }
                if (d.Cfc == 66)
                {
                    if (VerifyMoogleField(d)) verified.Add(d);
                    continue;
                }
                if (d.Cfc == 77)
                {
                    if (VerifyThunderField(d)) verified.Add(d);
                    continue;
                }
                var spawns = fields.Territories[d.Territory].Spawns;
                var finals = d.Bosses.Where(b => b.Role == "final").Select(b => b.BNpcNameId).ToHashSet();
                if (d.Cfc is 1 or 2 or 3 or 4 or 56 &&
                    (finals.Count != 1 || d.Bosses.Any(b => b.Role == "final" && b.RequiredSpawn == null))) continue;
                if (finals.Count == 0 || !d.Bosses.Where(b => b.Role == "final" || b.RequiredSpawn != null)
                    .All(b => b.RequiredSpawn is { } site
                    ? spawns.Count(s => site == (s.InstanceId, s.BNpcBaseId) && s.BNpcNameId == b.BNpcNameId) == 1
                    : spawns.Any(s => s.BNpcNameId == b.BNpcNameId))) continue;
                verified.Add(d);
                fields.InstanceFinalBosses[d.Territory] = finals;
            }
            dutyHost.FieldAvailable = d => verified.Contains(d) && HasDutyLanding(d);
        }
        LoadSheetActions(project);
        Console.WriteLine($"FIELD NONCE {(fixedSeed is null ? "random (one Guid per session)" : "fixed visit sequence")}; roam {(a.Roam ? "on (--roam)" : "off")}");
        foreach (var ability in catalog.Abilities)
            foreach (var source in ability.SourceActionIds) abilityByAction.TryAdd(source, ability.Id);
        if (catalog.RoleActionsLoaded)
            Console.WriteLine($"ROLE ACTIONS enabled (OF_ROLE_ACTIONS=1), 7542 -> {abilityByAction.GetValueOrDefault(7542, "unmapped")}");
        var existing = runs.ListCharacters(Owner).FirstOrDefault();
        runs.CanVisitAsArtisan = fields.CanVisitWithJob;
        CharacterId = existing?.CharacterId ?? "local-tester";
        if (existing is null) runs.CreateCharacter(Op("create"), "THM", a.CharacterName);
        if (existing is null && encounters.Equipment.TryGetValue("starter.thm.staff", out var staff))
        {
            runs.GrantEquipment(Op("starter-staff"), "starter.thm.staff");
            runs.Equip(Op("starter-staff-equip"), staff);
        }
        loadedId = CharacterId;
        if (runs.GetCharacter(Owner, CharacterId).Run is null) GrantTestLevel();      // in a field run: EnterTerritory does it
        var profile = runs.GetCharacter(Owner, CharacterId);
        if (profile.Run is { } run && run.Mode != RunMode.Field) throw new InvalidOperationException("character is in a non-field run: " + run.Id);
        // Bootstrapping the first character in a field would overwrite its saved city
        // before the lobby can select it. Keep explicit field/test starts intact.
        var start = a.Territory;
        if (!a.ExplicitTerritory && start == 140 && !a.StartNearMonster && a.StartNearInstance == 0 &&
            profile.Run is null && profile.Career.TownLocation is { TerritoryId: >= 128 and <= 133 } city &&
            territories.Maps.ContainsKey(city.TerritoryId))
            start = city.TerritoryId;
        EnterTerritory(start);
        if (a.StartNearInstance != 0) MoveNearInstance(a.StartNearInstance);
        else if (a.StartNearMonster) MoveNearMonster();
        RememberStart();
        var prog = TrackProgress(Career());
        shownLevel = prog?.Level ?? 1; shownExp = prog?.Experience ?? 0;
        AttachActivities(project);
        Console.WriteLine($"SPAWNS {territory}: " + (fields.Territories.TryGetValue(territory, out var ft)
            ? $"{ft.Spawns.Count} placements, source {(ft.Spawns.FirstOrDefault()?.StatSource ?? "none")}; issues {ft.Issues.Count}: {string.Join(" / ", ft.Issues.Take(3))}" : "not a field"));
    }

    // ------------------------------------------------------------------ E8 item 2: level-scaled max HP (implementation_choice)
    public static Func<string, int, int>? LoadLevelHealth(string project)
    {
        var lazy = new Lazy<PlayerStatPipeline?>(() => PlayerStatPipeline.LoadForOriginalHost(project, Console.WriteLine));
        return LoadLevelHealth(project, () => lazy.Value);
    }

    private static Func<string, int, int>? LoadLevelHealth(string project, Func<PlayerStatPipeline?> resolve)
    {
        var path = Path.Combine(project, "data/original-client/level-health.json");
        if (!File.Exists(path)) { Console.WriteLine("LEVEL HP: level-health.json missing; rules default 1000 + gear"); return null; }
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var table = doc.RootElement.GetProperty("maxHp").EnumerateObject()
            .ToDictionary(p => p.Name, p => p.Value.EnumerateArray().Select(v => v.GetInt32()).ToArray(), StringComparer.OrdinalIgnoreCase);
        Console.WriteLine($"LEVEL HP: {doc.RootElement.GetProperty("rule").GetString()} ({doc.RootElement.GetProperty("tier").GetString()}) for {table.Count} jobs; THM Lv24 {table["THM"][23]}, Lv35 {table["THM"][34]}");
        return (job, level) =>
        {
            if (!table.TryGetValue(job, out var row))
            {
                if (job is "MCH" or "DRK" or "AST" && resolve() is { } stats && stats.Knows(job, level))
                    return stats.HpFor(job, level, stats.BaseAttributes(job, level, 0)["VIT"]);
                return 1000;
            }
            if (level > row.Length && resolve() is { } pipeline)
            {
                int effective = pipeline.StatLevel(level);
                if (effective > row.Length && pipeline.Knows(job, effective))
                    return Math.Max(1, pipeline.HpFor(job, effective, pipeline.BaseAttributes(job, effective, 0)["VIT"]));
            }
            return row[Math.Clamp(level, 1, row.Length) - 1];
        };
    }

    // ------------------------------------------------------------------ E5 (2026-12-06): sheet cast times, start point, levels
    /// <summary>Client Action sheet values (data/original-client/thm-progression.json, generated from the installed TC Action
    /// sheet: Cast100ms @0x14, Recast100ms @0x16). The rules' own ability data must agree on the base values; project
    /// modifiers (V3.1 run passives such as the level-one Quick Incantation 0.85) stay rules-only and reach the client through
    /// the ActorCast echo.</summary>
    private readonly Dictionary<int, (double Cast, double Recast, int Level)> sheetActions = [];
    private readonly Dictionary<int, int> sheetCharges = [];
    private static double SheetNumber(JsonElement g, string key, double fallback = 0) =>
        g.ValueKind == JsonValueKind.Object && g.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : fallback;
    /// <summary>Same lookup as Reimagined.Combat Gameplay.AtLevel (internal there): the highest level key not above `level`.</summary>
    private static double SheetAtLevel(JsonElement g, string key, int level, double fallback)
    {
        if (g.ValueKind != JsonValueKind.Object || !g.TryGetProperty(key, out var map) || map.ValueKind != JsonValueKind.Object) return fallback;
        var threshold = -1;
        foreach (var p in map.EnumerateObject())
            if (int.TryParse(p.Name, out var l) && l <= level && l > threshold && p.Value.ValueKind == JsonValueKind.Number) { threshold = l; fallback = p.Value.GetDouble(); }
        return fallback;
    }
    private double playerSpeedFactor = 1;
    private readonly Dictionary<string, string?> hitIds = new(StringComparer.Ordinal);   // E24: actors hit (not DoT/HoT) in the current diff
    /// <summary>E24 timing audit item 3 (implementation_choice until the .tmb hit frames are read): the delay the front holds a
    /// hit's HP (bridge_front.py HIT_DELAY_S reads the same OF_HIT_DELAY_S, default 0.6 s).</summary>
    public static double HitDelaySeconds => double.TryParse(Environment.GetEnvironmentVariable("OF_HIT_DELAY_S"),
        System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var d) ? Math.Max(0, d) : 0.6;   // E24 timing audit: the GCD factor last given to the rules (CLIENTCAST expectation)
    public List<string> SheetMismatches { get; } = [];

    private void LoadSheetActions(string project)
    {
        var path = Path.Combine(project, "data/original-client/thm-progression.json");
        if (!File.Exists(path)) { Say("thm-progression.json missing: no sheet cast check"); return; }
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        foreach (var row in doc.RootElement.GetProperty("actions").EnumerateArray())
            sheetActions[row.GetProperty("actionId").GetInt32()] = (row.GetProperty("cast100ms").GetInt32() / 10.0,
                row.GetProperty("recast100ms").GetInt32() / 10.0, row.GetProperty("level").GetInt32());
        // lane-jobs: the other ARR classes and their jobs (data/original-client/progression/*.json, same row fields). NOT COMPILED.
        // work/lane-jobs/rules-vs-sheet.json: a Python replica of the loop below finds 0 cast/gcd mismatches over all classes.
        var progressionDir = Path.Combine(project, "data/original-client/progression");
        if (Directory.Exists(progressionDir))
            foreach (var file in Directory.GetFiles(progressionDir, "*.json").Where(f => !f.EndsWith("later-jobs.json")))
            {
                using var cls = JsonDocument.Parse(File.ReadAllBytes(file));
                foreach (var row in cls.RootElement.GetProperty("actions").EnumerateArray())
                {
                    sheetActions.TryAdd(row.GetProperty("actionId").GetInt32(), (row.GetProperty("cast100ms").GetInt32() / 10.0,
                        row.GetProperty("recast100ms").GetInt32() / 10.0, row.GetProperty("level").GetInt32()));
                    if (row.TryGetProperty("maxCharges", out var mc) && mc.TryGetInt32(out var charges))
                        sheetCharges.TryAdd(row.GetProperty("actionId").GetInt32(), Math.Max(1, charges));
                }
            }
        foreach (var ability in catalog.Abilities)
            foreach (var source in ability.SourceActionIds)
            {
                if (!sheetActions.TryGetValue(source, out var sheet) || ability.Gameplay.ValueKind != JsonValueKind.Object) continue;
                if (ability.Gameplay.TryGetProperty("castSeconds", out var cs) && cs.TryGetDouble(out var cast) && Math.Abs(cast - sheet.Cast) > 0.01)
                    SheetMismatches.Add($"{ability.Id} (Action {source}): rules castSeconds {cast} vs sheet {sheet.Cast}");
                if (ability.Gameplay.TryGetProperty("gcdSeconds", out var gs) && gs.TryGetDouble(out var gcd) && sheet.Cast > 0 && Math.Abs(gcd - sheet.Recast) > 0.01)
                    SheetMismatches.Add($"{ability.Id} (Action {source}): rules gcdSeconds {gcd} vs sheet {sheet.Recast}");
                // E24 timing audit item 8: the recast of an ability (at the sheet's unlock level, so trait reductions recorded in
                // cooldownByPermanentLevel above that level do not count) and its charges against the Action sheet.
                if (ability.Gameplay.TryGetProperty("cooldownSeconds", out var cds) && cds.TryGetDouble(out var flatCd) && sheet.Recast > 0 &&
                    SheetAtLevel(ability.Gameplay, "cooldownByPermanentLevel", sheet.Level, flatCd) is var cdAtLevel && Math.Abs(cdAtLevel - sheet.Recast) > 0.01)
                    SheetMismatches.Add($"{ability.Id} (Action {source}): rules cooldownSeconds {cdAtLevel} at Lv{sheet.Level} vs sheet {sheet.Recast}");
                if (sheetCharges.TryGetValue(source, out var sheetMax))
                {
                    var rulesMax = SheetNumber(ability.Gameplay, "arrowChargeGroup") > 0 ? (int)SheetNumber(ability.Gameplay, "baseCharges", 1)
                        : (int)SheetAtLevel(ability.Gameplay, "chargesByPermanentLevel", sheet.Level, SheetNumber(ability.Gameplay, "maxCharges", 1));
                    if (Math.Max(1, rulesMax) != sheetMax)
                        SheetMismatches.Add($"{ability.Id} (Action {source}): rules charges {Math.Max(1, rulesMax)} at Lv{sheet.Level} vs sheet {sheetMax}");
                }
            }
        Console.WriteLine($"SHEET actions {sheetActions.Count}; cast/gcd/cooldown/charges mismatches against the rules data: {SheetMismatches.Count}");
        foreach (var m in SheetMismatches) Console.WriteLine("  SHEET MISMATCH " + m);
    }

    /// <summary>Checks only: the rules' own view of the player (abilities, element state, MP).</summary>
    public string DebugPlayer() => fields.Present(CharacterId) && fields.WorldOf(CharacterId).Snapshot().Actors.FirstOrDefault(p => p.Id == CharacterId) is { } me
        ? $"abilities [{string.Join(",", me.Abilities.Keys)}] AF{me.AstralFire} UI{me.UmbralIce} max{me.ElementalMaximum} MP {me.Mana}/{me.MaxMana}" : "absent";
    public string DebugActors() => fields.Present(CharacterId)
        ? string.Join("; ", fields.WorldOf(CharacterId).Snapshot().Actors.Select(p => $"{p.JobId} MP {p.Mana}/{p.MaxMana} AF{p.AstralFire} UI{p.UmbralIce}")) : "absent";
    public string SpawnSource() => fields.Territories.TryGetValue(territory, out var f) ? f.Spawns.FirstOrDefault()?.StatSource ?? "none" : "none";

    public double? SheetCastSeconds(int actionId) => sheetActions.TryGetValue(actionId, out var v) ? v.Cast : null;

    /// <summary>E11 study only (OF_STUDY_NATIVE=1): the fake client's own straight-line MoveTo step, with the rules' character mover
    /// standing in for the client's collision. Null when absent.</summary>
    public Vector3? StudyMove(Vector3 from, Vector3 delta) =>
        fields.Territories.TryGetValue(territory, out var ft) ? ft.Map.Collision.Mover.Move(from, delta).Position : null;
    public Vector3? StudyPlayerFeet() => fields.Present(CharacterId) && fields.View(Career(), tick) is { } v
        ? new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z) : null;
    /// <summary>E11 checks only: move the rules' player position without a client report (a stale rules position).</summary>
    /// <summary>E12 self-test (original-front-native-path-v2): hop-by-hop routes from the player to the first idle placement at least
    /// <paramref name="minMeters"/> away (as the walk does: plan, go to the partial end, plan again). Returns the planar distance at the
    /// start and after the last hop, the hop kinds, and whether any graph stayed pending for 30 s.</summary>
    public (double Start, double End, string Hops) StudyFarRoute(double minMeters)
    {
        if (StudyPlayerFeet() is not { } here) return (0, 0, "absent");
        var skip = new HashSet<string>(StringComparer.Ordinal);
        (string Id, string Name, int Level, double X, double Y, double Z)? far = null;
        for (var i = 0; i < 400; i++)
        {
            var f = fields.NearestIdleMonster(CharacterId, 0, RoamRadius, RoamVerticalLimit, skip.Contains);
            if (f is not { } m) break;
            if (Math.Sqrt((m.X - here.X) * (m.X - here.X) + (m.Z - here.Z) * (m.Z - here.Z)) >= minMeters) { far = f; break; }
            skip.Add(m.Id);
        }
        if (far is not { } g) return (0, 0, "no placement that far");
        var goal = new Vector3((float)g.X, (float)g.Y, (float)g.Z);
        var start = Planar(here, goal); var at = here; var hops = new List<string>(); var wp = new List<Vector3>();
        for (var hop = 0; hop < 8; hop++)
        {
            var r = PcbCombatGeometry.TowardResult.Pending;
            var elapsed = System.Diagnostics.Stopwatch.StartNew();
            var before = fields.RegionsDebug(CharacterId);
            for (var w = 0; w < 600 && r == PcbCombatGeometry.TowardResult.Pending; w++)
            { r = fields.FindWalkPathToward(CharacterId, at, goal, wp); if (r == PcbCombatGeometry.TowardResult.Pending) Thread.Sleep(50); }
            Console.Error.WriteLine($"E12 hop {hop+1} tile {RegionalWalkGraphs.Tile(at)} {r} after {elapsed.ElapsedMilliseconds}ms " +
                $"region before [{before}] after [{fields.RegionsDebug(CharacterId)}]");
            // Observe late completion without retrying the assertion or moving the recorded endpoint.
            if (r == PcbCombatGeometry.TowardResult.Pending && Environment.GetEnvironmentVariable("SUITE_TRACE_E12") == "1"
                && fields.Territories.TryGetValue(territory, out var area))
            {
                area.Regions.WaitIdle(TimeSpan.FromSeconds(60));
                var latePath = new List<Vector3>();
                var late = fields.FindWalkPathToward(CharacterId, at, goal, latePath);
                Console.Error.WriteLine($"E12 diagnostic only: {late} after {elapsed.ElapsedMilliseconds}ms, " +
                    $"remaining {(latePath.Count > 0 ? Planar(latePath[^1], goal) : Planar(at, goal)):F1}m [{fields.RegionsDebug(CharacterId)}]");
            }
            if (Environment.GetEnvironmentVariable("SUITE_COMPARE_E12") == "1" &&
                r is PcbCombatGeometry.TowardResult.Full or PcbCombatGeometry.TowardResult.Partial)
            {
                var region = fields.Territories[territory];
                var observed = region.Regions.For(at) ?? throw new InvalidOperationException("E12 missing graph");
                var serial = Reimagined.Geometry.PcbDerivedWalkGraph.Flood(region.Map.Collision.Mover,
                    [at + new Vector3(0, 0.5f, 0)], out _, maxRadius: RegionalWalkGraphs.Radius);
                if (serial.NodeCount != observed.NodeCount || serial.Truncated != observed.Truncated)
                    throw new InvalidOperationException("E12 graph size drift");
                var edgeCount = 0;
                for (var node = 0; node < serial.NodeCount; node++)
                {
                    if (serial.NodePosition(node) != observed.NodePosition(node) ||
                        !serial.Successors(node).SequenceEqual(observed.Successors(node)))
                        throw new InvalidOperationException($"E12 graph mismatch at node {node}");
                    edgeCount += serial.Successors(node).Length;
                }
                Console.Error.WriteLine($"E12 serial parity: hop {hop+1} nodes {observed.NodeCount}, directed edges {edgeCount}");
            }
            hops.Add(r.ToString());
            if (r is not (PcbCombatGeometry.TowardResult.Full or PcbCombatGeometry.TowardResult.Partial) || wp.Count == 0) break;
            at = wp[^1];
            if (r == PcbCombatGeometry.TowardResult.Full) break;
        }
        return (start, Planar(at, goal), string.Join(",", hops));
    }
    public void StudyPlaceRulesPlayer(Vector3 feet) { if (fields.Present(CharacterId)) fields.SyncClientPosition(CharacterId, feet, 0); }
    public string StudyNavCounters() => $"segments {NavSegments} routes {NavRoutes} straight {NavStraight} stucks {NavStucks} unroutable {NavUnroutable} manual walks {ManualWalks}";

    /// <summary>E9 checks/study only: the rules' snapshot of the character's field world (enmity tables, actors), or null.</summary>
    public CombatSnapshot? StudySnapshot() => fields.Present(CharacterId) ? fields.WorldOf(CharacterId).Snapshot() : null;

    public const string SelfTestNonce = "e8seed1";
    internal static Func<string> VisitSequence(string seed)
    {
        int visit=0;
        return () =>
        {
            int n=Interlocked.Increment(ref visit);
            return n==1 ? seed : seed+"-"+n.ToString(System.Globalization.CultureInfo.InvariantCulture);
        };
    }
    private bool heldLogged;
    private long heldSinceTick;          // E28 event-abort-cleanup: HOLD diagnostics (log only)
    private string lastEventAbort = "none";
    public bool FieldHeld => !clientReady && fields.Present(CharacterId);
    /// <summary>E16 (OF_DUTY=1, implementation_choice): while a duty is entered or cleared the client is in the instance territory, which this
    /// host does not simulate. The field world of the launch territory is frozen (no tick, no Diff: its monsters must never be spawned into
    /// the instance) and position reports are not applied to it. The duty-return arrival (ArriveTravel -> zone) resumes it.</summary>
    /// <summary>E23 OF_RAISE_PROMPT (default on, '0' = off): a raise on the player waits for the client's accept (rules and client in step).</summary>
    public bool RaisePrompt { get; set; } = Environment.GetEnvironmentVariable("OF_RAISE_PROMPT") != "0";
    public bool InDuty => dutyHost?.Active is { Phase: DutyPhase.Entered or DutyPhase.Cleared };
    /// <summary>E24 duty combat world (duty-instance-map-v1): OF_DUTY_COMBAT=0 returns to the E16 hold.</summary>
    public static bool DutyCombat => Environment.GetEnvironmentVariable("OF_DUTY_COMBAT") != "0";
    /// <summary>E24: the character stands in the duty's own instance map (rules simulate the duty: monsters, party, bosses).</summary>
    public bool InDutyWorld => InDuty && fields.Present(CharacterId) && fields.TerritoryOf(CharacterId) == dutyHost!.Active!.Duty.Territory;
    private bool dutyHeldLogged;
    private Vector3 startFeet; private double startFacing;
    private void RememberStart()
    {
        questHost?.RefreshSpawns(); // constructor, login and every ZoneChanged entry synchronize K1 placements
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
        var me0 = Career(); var lv = TrackProgress(me0)?.Level ?? 1;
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
        var p = TrackProgress(c,job);
        var level = p?.Level ?? 1; long exp = p?.Experience ?? 0, need = 0;
        for (var l = level; l < a.TestCareerLevel; l++) need += RunService.CareerExperienceToNext(l);
        need -= exp;
        if (need <= 0) return;
        runs.GrantCareerExperience(Op("test-level"), job, need);
        var after = TrackProgress(Career(),job) ?? throw new InvalidOperationException("Missing progress after EXP grant");
        Console.WriteLine($"TEST LEVEL {job} {level} -> {after.Level} (+{need} career EXP, test aid --test-career-level {a.TestCareerLevel})");
    }

    private Operation Op(string what) => operations.Next(what,Owner,CharacterId);
    private Career Career() => runs.GetCharacter(Owner, CharacterId).Career;

    // Career.Progress is keyed by the progression track, even while the
    // selected job and the kit sent to the client use a promoted job id.
    private JobProgress? TrackProgress(Career career,string? jobId=null) =>
        career.Progress.GetValueOrDefault(catalog.ProgressionTrack(jobId ?? career.SelectedJobId));

    private void EnterTerritory(int id)
    {
        if (id != territory) { questHost?.ResetMoogleEscort(); questHost?.HwJobs?.Reset(); questHost?.Batch?.Reset(); }
        townPositionOwner = null;
        if (fields.Present(CharacterId) && fields.TerritoryOf(CharacterId) == id) { territory = id; return; }
        var beforeResume = runs.GetCharacter(Owner, CharacterId);
        var profile = fields.DropStaleQuestBattle(beforeResume);
        bool abandoned = beforeResume.Run != null && profile.Run == null;
        // Never adopt the level sync, party or ticket of a battle with no live world.
        if (abandoned && profile.Career.TownLocation is { } origin &&
            (territories.Maps.ContainsKey(origin.TerritoryId) ||
             territories.FieldMaps.TryGetValue(origin.TerritoryId,out var field) && field.Kind != "instance" && fields.IsField(origin.TerritoryId)))
            id = origin.TerritoryId;
        if (fields.IsField(id))
        {
            if (profile.Run is { Mode: RunMode.Field } || abandoned && profile.Career.TownLocation?.TerritoryId == id)
                fields.Resume(profile, tick);
            // E5 implementation_choice: V3.1 freezes draft eligibility at run entry (RunService PermanentLevelAtEntry), so a field
            // run resumed from an earlier session would never offer actions unlocked by the levels gained since. A new host
            // session that finds such a run ends it (career EXP was already credited per kill; the position is kept) and starts
            // a fresh field run at the saved spot, so e.g. Fire (THM Lv2) can be offered and cast.
            if (fields.Present(CharacterId) && runs.GetCharacter(Owner, CharacterId) is { Run: { Mode: RunMode.Field } old } p2 &&
                TrackProgress(p2.Career) is {} lv && (old.PermanentLevelAtEntry < lv.Level || lv.Level < a.TestCareerLevel))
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
    private void Emit(object message)
    {
        var line = JsonSerializer.Serialize(message, json);
        // E11: every host warp (ActorSetPos at the front) opens the ground-snap window of the position handler
        if (line.StartsWith("{\"type\":\"warp\"", StringComparison.Ordinal)) snapSettleUntil = tick + (long)(SnapSettleSeconds * CombatWorld.TicksPerSecond);
        lock (gate) outbox.Add(line);
    }

    // ------------------------------------------------------------------ E11 item 3: manual control wins (original-front-manual-move-v1)
    /// <summary>implementation_choice (rule original-front-manual-move-v1): the client's own position reports that are not the host's
    /// MoveTo, its stop (<see cref="MoveStopSettleSeconds"/>) or a host warp/entry ground snap (<see cref="SnapSettleSeconds"/>) are the
    /// human walking: taken as truth (never snapped back), the cast in progress is interrupted as in the original
    /// (CombatWorld.NoteClientWalk), the planners see a moving player for <see cref="ManualHoldSeconds"/> after the last such report
    /// (instants only; auto-casting resumes when the player stops), and automatic movement (roam, approach) is paused for
    /// <see cref="ManualPauseSeconds"/>. With roaming off (the Play-Original default) the host never moves the player.</summary>
    public const double ManualHoldSeconds = 1.0, ManualPauseSeconds = 8, SnapSettleSeconds = 3, MoveStopSettleSeconds = 1.0;
    private long manualPauseUntil, snapSettleUntil, moveStopSettleUntil, lastManualTick = long.MinValue / 2;
    /// <summary>E11: client reports closer than this to the previous report mean the client stands still (MEASURED e11-c1/c2: the
    /// standing client repeats its point exactly, the MoveTo stop drifts 0.15 m; a walk moves ~2 m per report pair).</summary>
    public const float ClientStillMeters = 0.3f;
    private Vector3? lastClientFeet; private long lastClientReportTick;
    public const double ClientReportGapSeconds = 0.6;
    public int ManualWalks { get; private set; }
    public int ManualWalkReports { get; private set; }
    public bool ManualPaused => tick < manualPauseUntil;
    /// <summary>E24: the player is in a cutscene (front command "scene on" / "scene off"): Tick holds the world.</summary>
    public bool InScene { get; private set; }
    private void NoteManualWalk(Vector3 feet)
    {
        ManualWalkReports++;
        // a new walk when the previous manual report is older than the hold window
        if (tick - lastManualTick > (long)(ManualHoldSeconds * CombatWorld.TicksPerSecond))
        {
            ManualWalks++;
            Console.WriteLine($"TIMELINE manual-walk start at ({feet.X:F2},{feet.Z:F2}) tick={tick} hostT={Now():F3}");
        }
        lastManualTick = tick;
        manualPauseUntil = tick + (long)(ManualPauseSeconds * CombatWorld.TicksPerSecond);
        if (roam is not null) StopRoam("manual walk");
    }

    public List<string> Drain() { lock (gate) { var copy = outbox.ToList(); outbox.Clear(); return copy; } }

    // ------------------------------------------------------------------------------------------------ front -> rules
    public void Handle(JsonObject m)
    {
        var type = (string?)m["type"] ?? "";
        // Entries, pending registrations and return tickets belong to the current actor.
        // A refused selection must leave the active world's visibility and ready state intact.
        if (type == "select" && (dutyHost?.Active != null || qbInstance?.Current != null ||
            contestAttempt?.Active == true || contestVictory != null))
        {
            var requested = m["careerId"] is JsonValue requestedValue &&
                requestedValue.TryGetValue<string>(out var key) ? key : null;
            Emit(new { type = "select-failed", careerId = requested, reason = "instance-active" });
            return;
        }
        if (type is "hello" or "select" or "event-abort" or "bye" or "zonejump")
            questHost?.ArtisanHandIns?.Invalidate();
        if (type is "hello" or "select" or "event-abort" or "bye" or "zonejump" or "city-logout")
            questHost?.Batch?.Reset();
        if (HandleActivity(type, m)) return;
        switch (type)
        {
            case "hello":
                if (clientReady && (InDuty || qbInstance?.Current != null))
                {
                    EmitEntered("entered");
                    break;
                }
                shown.Clear(); shownStatus.Clear(); lastParty = []; shownGauge = NoGauge; clientReady = false;
                eventCursor = fields.Present(CharacterId) ? fields.WorldOf(CharacterId).LastEventSequence : 0;
                EmitEntered("entered");
                break;
            case "city-logout":
                dutyHost?.CancelPendingFieldTrial();
                // Logout to title keeps the rules connection open.
                FlushCityPosition();
                break;
            case "select":
                dutyHost?.CancelPendingFieldTrial();
                // Older fronts can reselect without sending a logout.
                FlushCityPosition();
                // Charamake (docs/original-client-charamake.md): the lobby's GameLogin picked a lobby record.
                shown.Clear(); shownStatus.Clear(); lastParty = []; shownGauge = NoGauge; clientReady = false;
                var before = CharacterId;
                try { SelectCharacter(m); }
                catch (Exception e) when (e is RuleException or ArgumentException or InvalidOperationException or KeyNotFoundException)
                {
                    // the front refuses the login (lobby NackReply) and the previous character stays active
                    Console.WriteLine($"CHARAMAKE select refused: {e.GetType().Name} {e.Message}");
                    if (CharacterId != before) { CharacterId = before; try { EnterTerritory(territory); } catch (ArgumentException) { } }
                    Emit(new { type = "select-failed", careerId = (string?)m["careerId"], reason = e.Message });
                    break;
                }
                eventCursor = fields.Present(CharacterId) ? fields.WorldOf(CharacterId).LastEventSequence : 0;
                EmitEntered("entered");
                break;
            case "sync":
                // The front attached this zone connection (PlayerSpawn sent): everything visible is (re)sent by the next diff.
                shown.Clear(); shownStatus.Clear(); lastParty = []; shownGauge = NoGauge;
                break;
            case "ready":
                // E5: the client finished loading (FinishZoning trigger): auto-engage may start.
                clientReady = true;
                ObserveLeviathanReturn();
                snapSettleUntil = tick + (long)(SnapSettleSeconds * CombatWorld.TicksPerSecond);   // E11: the spawn point ground snap
                lastStatsKey = "";   // E21: re-emit the stats now the front is in the world (the login emit had no listener; MEASURED e21-ecc batch 7)
                break;
            case "pos" when InDuty && !InDutyWorld:
                break;          // E16: instance coordinates never move the character in the launch field world
            case "pos":
            {
                var feet = new Vector3((float)(double)m["x"]!, (float)(double)m["y"]!, (float)(double)m["z"]!);
                var rot = (double?)m["rot"] ?? 0;
                activities.Moved(territory, feet);
                // Never carry a pending selection through a walk away and back. Repeated still
                // reports are common. The hand-in also rechecks its starting position on confirm.
                if (questHost?.ArtisanHandIns is { } handIns)
                {
                    var at = StudyPlayerFeet() ?? townFeet;
                    var facing = fields.Present(CharacterId) && fields.View(Career(), tick) is { } placed
                        ? placed.Self.Facing : townFacing;
                    if (!float.IsFinite(Vector3.DistanceSquared(at, feet)) || !double.IsFinite(rot) ||
                        Vector3.DistanceSquared(at, feet) > 0.01f ||
                        Math.Abs(Math.IEEERemainder(rot - facing, Math.Tau)) > 0.1)
                        handIns.Invalidate();
                }
                // E11 (e11-c1: a cast cancelled with "movement" 1.1 s after a MoveTo stop, while the client reported the same point
                // twice): a walk is the client's own reports changing; a report equal to the previous one (the client standing still)
                // that differs from the rules position is a stale rules position, never a manual walk
                // e11-p1: a changed point after a long silence (the previous report > ClientReportGapSeconds ago) is a report the host never
                // saw (the stop point of a MoveTo), not a walk: a walking client reports every ~0.33 s (MEASURED e11-mv1)
                var clientStill = lastClientFeet is { } lf && (new Vector2(feet.X - lf.X, feet.Z - lf.Z).Length() < ClientStillMeters &&
                    Math.Abs(feet.Y - lf.Y) < 0.5f || tick - lastClientReportTick > (long)(ClientReportGapSeconds * CombatWorld.TicksPerSecond));
                lastClientFeet = feet; lastClientReportTick = tick;      // e11-c3: also for reports ignored just below (the stop point arrived in the quiet window)
                // E10: the rules walk the human while roaming; the client's reports of those ActorSetPos warps keep arriving for a moment
                // after the walk ends (e10b: two "relocated" cancels 0.3 s after roam-end), so they are ignored for 1.5 s more
                if (roam is not null && !roamNative || tick < roamPosQuietUntil) { roamIgnoredPos++; break; }
                // E11 (original-front-manual-move-v1): a report is the host's own doing while a host MoveTo runs, shortly after it was
                // stopped, or shortly after a host warp/ActorSetPos/entry (ground snap); any other real move is the human walking
                var hostMove = roam is not null && roamNative || tick < moveStopSettleUntil;
                var afterSnap = tick < snapSettleUntil;
                if (clientStill && !hostMove && !afterSnap) afterSnap = true;
                // E10 (e10c: two more "relocated" cancels 1.7 s after roam-end): a small difference during a cast right after a host move
                // is the ground snap of the last ActorSetPos / the MoveTo's stop, not a walk; applied after the cast instead of cancelling
                // it. E11: only inside those windows (the E10 rule also swallowed the first 2 m of a manual walk during a cast)
                if ((hostMove || afterSnap) && fields.Present(CharacterId) && fields.WorldOf(CharacterId).IsCasting(CharacterId) && fields.View(Career(), tick) is { } pv &&
                    Math.Sqrt((pv.Self.X - feet.X) * (pv.Self.X - feet.X) + (pv.Self.Z - feet.Z) * (pv.Self.Z - feet.Z)) < 2.0 && Math.Abs(pv.Self.Y - feet.Y) < 3.0)
                { castPosDeferred++; break; }
                if (fields.Present(CharacterId))
                {
                    bool timedWalk=!hostMove && !afterSnap && a.ClientTimed;
                    bool acceptedMove=timedWalk
                        ? fields.SyncClientWalk(CharacterId,feet,rot,ManualHoldSeconds)
                        : fields.SyncClientPosition(CharacterId,feet,rot);
                    if (timedWalk && acceptedMove) NoteManualWalk(feet);
                    if (acceptedMove && clientReady && territory==613 && !InDuty && qbInstance?.Current==null &&
                        questHost?.Batch?.Contains(68020)==true && Environment.GetEnvironmentVariable("OF_DIVE")=="1" &&
                        fields.RubyPassage(Op("ruby-gate")) is {} crossing)
                    {
                        var p=crossing.Point;
                        Emit(TravelHost.WaterFrame(new {type="warp",territory,x=(double)p.X,y=(double)p.Y,z=(double)p.Z,
                            rot=crossing.Facing,reason="ruby gate",mounted=crossing.Mounted},
                            CharacterId,"gate",crossing.Diving ? "dive":"foot"));
                        lastClientFeet=p;
                    }
                }
                else if (float.IsFinite(feet.X) && float.IsFinite(feet.Y) && float.IsFinite(feet.Z) && double.IsFinite(rot))
                {
                    townFeet = feet; townFacing = rot;
                    townPositionOwner = clientReady && !InDuty && qbInstance?.Current is null &&
                        territory is >= 128 and <= 133 ? CharacterId : null;
                }
                questHost?.Batch?.CheckPending();
                break;
            }
            case "mail-op": Emit(mailHost is not null ? mailHost.Handle(m) : new { type = "mail-result", ctx = (long?)m["ctx"] ?? 0, op = (string?)m["op"] ?? "", accepted = false, reason = "mail-disabled" }); break;   // adapt-mail HOOK
            case "store-sync" or "store-op":
                Emit(storeHost is not null ? storeHost.Handle(m) : new { type = type == "store-sync" ? "store-state" : "store-result", ctx = (long?)m["ctx"] ?? 0,
                    op = (string?)m["op"] ?? type, accepted = false, reason = "store-disabled", error = "store-disabled" });
                break;
            case E27.RepairMateriaHost.NpcMessage or E27.RepairMateriaHost.RepairMessage or E27.RepairMateriaHost.MeldMessage when e27Repair is not null: if (e27Repair.Handle(m) is { } e27Answer) Emit(e27Answer); break;
            case E27.GatheringWireHost.MessageType: Emit(E27.GatheringWireHost.Handle(gatherHost, m)); break;   // E27 wire-gathering (refused gathering-disabled when off)
            case "craft-sync" or "craft-op": Emit(craftHost?.Handle(m) ?? E27.CraftingWireHost.Disabled(m)); break;   // E27 wire-crafting
            case "market-op": Emit(marketHost is not null ? marketHost.Handle(m) : E27AdaptMarketHost.Disabled(m)); break;
            case "inv-sync":
                if (inventory is not null) Emit(inventory.Sync());
                break;
            case "inv-op":
                if (inventory is not null) { Emit(inventory.Operate(m)); ApplyPlayerStats(tick); }   // E21: equip/unequip changes the stats live
                break;
            case "quest-sync":      // without quest data (files not copied, OF_NO_QUESTS=1) the front still gets an empty log, so it builds its NPC flow
                if (questHost is null) Say("quests: not attached (data/original-client/quests/playable.json missing or OF_NO_QUESTS=1): empty quest log");
                Emit(questHost is not null ? questHost.Sync() : QuestHost.EmptyState());
                break;
            case "shop-op" when e27Shops?.Guard(m) is { } e27ShopAnswer: Emit(e27ShopAnswer); break;   // E27 wire-shops: stale-shop buy-back refusal, else QuestHost below
            case "aetheryte-op" when TravelHost.ChapterAttuneRefusal(travelHost, m) is { } crystalRefusal:
                Emit(crystalRefusal);
                break;
            case "quest-subdue":
                Emit(clientReady && !InDuty && qbInstance?.Current==null && questHost?.Batch!=null
                    ? questHost.OnBatchSubdue(fields,CharacterId,m) : QuestHost.SubdueDenied());
                break;
            case "quest-op" or "shop-op" or "aetheryte-op":
            case "quest-grant" when Environment.GetEnvironmentVariable("OF_QUEST_TEST_AID") == "1":   // TEST AID, never part of acceptance play
                if (type == "quest-op" && e27Tribes?.BeforeAccept(m, DateTimeOffset.UtcNow) is { } tribeRefused) { Emit(tribeRefused); break; }   // E27 c5-sys-beast-tribes: allowance / rank refusal
                var wasWorkshopRide = type=="quest-op" && (int?)m["questId"]==66541 &&
                    (string?)m["op"] is "range" or "abandon" && Career().ClientTravel?.Mounted==14;
                var rideId=type=="quest-op" ? (int?)m["questId"] ?? 0 : 0;
                var rideAction=rideId is 68840 or 68020 && questHost?.Batch?.Contains(rideId)==true;
                int rideBefore=rideAction ? Career().ClientTravel?.Mounted ?? 0 : 0;
                if ((questHost is not null ? questHost.Handle(m) : QuestHost.NotAttached(m)) is { } questAnswer)
                {
                    if (questHost?.Batch?.TakeTravel(m) is {} trip)
                        questAnswer = EmitMsqTravel(questAnswer,trip);
                    else Emit(questAnswer);
                    if (wasWorkshopRide && Career().ClientTravel?.Mounted==0)
                        Emit(new {type="travel-update",reason="workshop",mounted=0,released=Array.Empty<string>()});
                    if (rideAction && (Career().ClientTravel?.Mounted ?? 0)!=rideBefore)
                    {
                        if (rideBefore is 198 or 118)
                            Emit(new {type="travel-update",reason="quest-ride",mounted=0,released=Array.Empty<string>()});
                        else if (runs.QuestRideSnapshot(Op("quest-ride")) is {} loan)
                        {
                            if (loan.Mounted==118 && StudyPlayerFeet() is {} here)
                            {
                                var frame=TravelHost.Result((long?)m["ctx"]??0,loan with {Territory=territory,
                                    X=here.X,Y=here.Y,Z=here.Z,Facing=fields.View(Career(),tick)!.Self.Facing});
                                Emit(TravelHost.WaterFrame(frame,CharacterId,"loan",loan.Diving ? "dive":"foot"));
                            }
                            else Emit(TravelHost.Result(0,loan));
                        }
                    }
                    if (type == "quest-op" && e27Tribes?.AfterQuest(m, questAnswer, DateTimeOffset.UtcNow) is { } tribeResult) Emit(tribeResult);   // E27 c5-sys-beast-tribes: ledger after the quest host
                    // E26-opening: the quest-result goes out first (front: UpdateQuest and the event's EventFinish), then the zone change
                    if (openingOn && type == "quest-op" && (string?)m["op"] == "accept") OpeningExitOnAccept(m, questAnswer);
                    // E27 quest-battle: an accepted instance entry is followed by the zone-in request (after the quest-result: the prompt's EventFinish first)
                    if (qbInstance?.TakePendingEnter() is { } qbEnter) { Emit(qbEnter); Console.WriteLine($"QB enter {JsonSerializer.Serialize(qbEnter, json)}"); }
                }
                // Owner 2026-12-08 original kit: a completed class quest (e.g. 65886 Scathe) or its quest EXP teaches at once
                if (type == "quest-op" && (string?)m["op"] == "complete" && runs.OriginalKitRuns && fields.Present(CharacterId))
                {
                    try { runs.RefreshOriginalKit(Op("original-kit-quest")); fields.Sync(CharacterId); }
                    catch (RuleException error) { Say("original kit refresh after quest refused: " + error.Code); }
                }
                // E22 quest-wire P6: quest EXP is shown at once (town included)
                if (type == "quest-op" && (string?)m["op"] == "complete")
                    try { var qp = runs.GetCharacter(Owner, CharacterId); EmitLevelIfChanged(Career(), qp, "quest"); }
                    catch (RuleException error) { Say("quest EXP display refused: " + error.Code); }
                break;
            case "city-flight" when travelHost is not null && Environment.GetEnvironmentVariable("OF_CITY_FLIGHT")=="1":
            {
                var desk=RoomWarpNow();
                bool buy=(bool?)m["commit"]==true && Environment.GetEnvironmentVariable("OF_CITY_FLIGHT_CONFIRM")=="1";
                var here=new TownLocation(desk.Territory,desk.Feet.X,desk.Feet.Y,desk.Feet.Z,townFacing);
                var result=desk.InDuty || desk.ZonePending || desk.InCombat || desk.DeathReturning || desk.Mounted
                    ? TravelOutcome.No(buy?"city-flight":"city-fare","busy")
                    : runs.CityFlight(Op("city-flight"),(int?)m["row"]??0,(int?)m["instance"]??0,here,buy);
                var ticket=TravelHost.Result((long?)m["ctx"]??0,result);
                Emit(ticket);
                ArriveIfMoved(ticket,"city flight",before:here);
                break;
            }
            case "travel-sync" or "travel-op" or "teleport" or "flight-sync":      // E17: flight-sync only from an OF_FLIGHT=1 front
                // travel lane (E14 merge): every request gets a travel-state / travel-result; a result that moved the character is followed
                // by the arrival (FieldWorlds.ArriveByClient or the town presence) and the normal `zone` message (front: PrepareZoning + InitZone)
                if (travelHost is null) { Emit(TravelHost.NotAttached(m)); break; }
                if (e27Teleport?.Before(m, territory) is { } e27Refused) { Emit(e27Refused); Console.WriteLine($"TRAVEL {type} {(string?)m["op"]} -> {JsonSerializer.Serialize(e27Refused, json)} (E27 wire-teleport guard)"); break; }
                var travelBefore = Career().TownLocation;      // E16: restored with the fee if the arrival is refused
                if (E27MountsMinionsHost.Wrap(runs, Op, m, travelHost.Handle, Say) is { } travelAnswer)   // E27 wire-mounts-minions: same as travelHost.Handle(m) unless OF_E27_MOUNTS_MINIONS=1
                {
                    Emit(travelAnswer);
                    Console.WriteLine($"TRAVEL {type} {(string?)m["op"]} -> {JsonSerializer.Serialize(travelAnswer, json)}");
                    ArriveIfMoved(travelAnswer, "travel " + ((string?)m["op"] ?? type), (bool?)m["commit"] ?? true, travelBefore);
                }
                break;
            case TreasureHuntHost.MessageType when treasureHunt is not null: Emit(treasureHunt.Handle(m)); break;   // E27 c5-sys-treasure-hunt: dig (refusals are results)
            case "estate-op":
                if (estateHost is null) Emit(DisabledResult("estate-result", "estate-disabled", m));
                else Emit(estateHost.Handle(m));
                break;
            case GoldSaucerHost.MessageType:
                Emit(SaucerResult(m));
                break;
            case "workshop-ride" when travelHost is not null && quests?.Find(66541)?.IsTrial == true:
            {
                if (!clientReady || InDuty || deathReturning || territory!=156 || !runs.RangeAttached ||
                    StudyPlayerFeet() is not { } feet || RoomWarpNow().InCombat) break;
                var seq = Career().ClientQuests?.Active.TryGetValue(66541, out var rideProgress) == true ? rideProgress.Seq : -1;
                if ((seq,(int?)m["scene"]) is not ((4,9) or (5,17) or (6,23) or (7,30))) break;
                var ride = runs.BoardWorkshopRide(Op("workshop-ride"),1006559,new TravelCtx(territory,false),feet);
                if (!ride.Accepted) { Console.WriteLine($"WORKSHOP ride refused: {ride.Reason}"); break; }
                Emit(TravelHost.Result(0,ride));
                var updated = runs.GetQuestSnapshot(Op("workshop-sync")).Active.Single(x=>x.Quest==66541);
                Emit(new { type="quest-update", entry=updated });
                break;
            }
            case "escape-move" when quests?.Find(66057)?.IsTrial==true:
            {
                var now=RoomWarpNow();
                if (now.InCombat || now.InDuty || now.DeathReturning || now.Mounted || now.ZonePending ||
                    Career().ClientQuests?.Active.TryGetValue(66057,out var step)!=true || step is null ||
                    territories.EscapeDestination(step.Seq,now.Territory,now.Feet) is not {} move) break;
                var pos=move.Pop.Position;
                ArriveTravel(move.Territory,pos.X,pos.Y,pos.Z,move.Pop.Facing,"escape staging");
                break;
            }
            case "envoy-flight" when roomWarps is not null && questHost is not null:
            {
                int envoyId=(int?)m["questId"] ?? 0;
                if (envoyId is not (66043 or 66064 or 66082) || quests?.Find(envoyId)?.IsTrial!=true ||
                    Career().ClientQuests?.Active.GetValueOrDefault(envoyId) is not {} envoy) break;
                var result=roomWarps.FlyEnvoy(runs,Op("envoy-arrival"),envoy,(int?)m["instance"] ?? 0,
                    (int?)m["scene"] ?? -1,territories,new RoomWarpPorts(RoomWarpNow,ArriveTravel,RoomWarpInside,Say,Console.WriteLine),envoyId);
                if (result?.Accepted!=true) Say($"{envoyId} boarding refused: {result?.Reason ?? "check the gangplank"}");
                else Emit(questHost.Sync());
                break;
            }
            case "command-room-entry" when roomWarps is not null:
            {
                int guideQuest=(int?)m["questId"] ?? 0;
                if (guideQuest is not (65983 or 65984 or 65985 or 66043 or 66081 or 66082 or 66087 or 66897) || quests?.Find(guideQuest) is not { } guideDef ||
                    (guideQuest!=65984 && !guideDef.IsTrial) || Career().ClientQuests is not { } guideLog) break;
                bool active=guideLog.Active.TryGetValue(guideQuest,out var activeGuide);
                if (active!=(guideQuest is 65983 or 65985 or 66081 or 66087 or 66897)) break;
                if (guideQuest==66897 && !LeviathanGuide(m,activeGuide)) break;
                if (guideQuest==66087 && !quests.Battles.Served(guideQuest)) break;
                int sequence=activeGuide?.Seq ?? 0, scene=(int?)m["scene"] ?? -1;
                var decision = guideQuest==66087 ? roomWarps.ShadowEntry(RoomWarpNow(),sequence,scene,territories,
                        (int?)m["npc"] ?? 0,(long?)m["instance"] ?? 0)
                    : guideQuest==66897 ? roomWarps.LeviathanEntry(RoomWarpNow(),activeGuide,territories)
                    : guideQuest is 66081 or 66082 ? roomWarps.AdmiralEntry(RoomWarpNow(),sequence,scene,territories,guideQuest)
                    : guideQuest is 65985 or 66043 ? roomWarps.LotusEntry(RoomWarpNow(),sequence,scene,territories,guideQuest)
                    : roomWarps.CommandRoomEntry(RoomWarpNow(),sequence,scene,territories,guideQuest);
                if (decision.Ok && decision.Record is { } entry)
                {
                    if (!ArriveTravel(entry.DestTerritory,entry.Dest.X,entry.Dest.Y,entry.Dest.Z,entry.DestFacing,$"{guideQuest} guide to {entry.DestTerritory}"))
                        Console.WriteLine($"{guideQuest} guide arrival refused");
                }
                else Console.WriteLine($"{guideQuest} guide refused: {decision.Reason}");
                break;
            }
            case "workshop-entry" when roomWarps is not null:
            {
                int guideQuest = (int?)m["questId"] ?? 0;
                if (guideQuest is not (66540 or 66541 or 66057) || quests?.Find(guideQuest)?.IsTrial != true) break;
                var seq = Career().ClientQuests?.Active.TryGetValue(guideQuest, out var progress) == true ? progress.Seq : 0;
                var decision = roomWarps.WorkshopEntry(RoomWarpNow(), seq, territories, guideQuest, (int?)m["scene"] ?? -1);
                if (decision.Ok && decision.Record is { } entry) RoomWarpInside(entry);
                else Console.WriteLine($"WORKSHOP entry refused: {decision.Reason}");
                break;
            }
            case RoomWarpHost.MessageType when roomWarps is not null:     // E26-ranges part B (OF_ROOM_WARP=1): a door click reported by the front
                roomWarps.Handle(m, territories, new RoomWarpPorts(RoomWarpNow, ArriveTravel, RoomWarpInside, Say, Console.WriteLine));
                break;
            case E27.HousingHost.MessageType when housingHost is not null: housingHost.Handle(m, E27.HousingHost.Served(territories), new RoomWarpPorts(RoomWarpNow, ArriveWard, RoomWarpInside, Say, Console.WriteLine)); break;   // E27 wire-housing (e27_housing_front.py)
            case "raise-answer":     // E23: the bridge relays the client's answer to the raise prompt (status 148 dialog)
                if (fields.Present(CharacterId))
                {
                    var answered = fields.WorldOf(CharacterId).AnswerRaise(CharacterId, (bool?)m["accepted"] ?? false);
                    Console.WriteLine($"RAISE answer from the client: {((bool?)m["accepted"] == true ? "accept" : "decline")} ({(string?)m["why"]}) pending={answered}");
                }
                break;
            case "death-return":
                DeathReturn((string?)m["why"] ?? "client");
                break;
            case "event-abort":     // E28 event-abort-cleanup (front OF_EVENT_ABORT only): log; never touches the quest log (abort = no progress)
                EventAbortReport(m);
                break;
            case "duty-director":     // E25 Sastasha director (front duty_sastasha.py): spawn held placements, statuses, test-aid moves
                DutyDirectorOp(m);
                break;
            case "quest-battle-op" when qbInstance is not null:     // E27 quest-battle: the client's leave (CT 808) relayed by the front
                if ((string?)m["op"]=="rosary")
                {
                    var accepted=qbInstance.Current is {Phase:"running",Def.QuestBattleId:60,PickupSent:true} active
                        && active.Nonce==(string?)m["battle"] && qbInstance.Due()==null
                        && fields.TakeInquestPickup(CharacterId,(int?)m["eobj"]??0,(int?)m["layout"]??0,tick);
                    Console.WriteLine($"QB60 rosary accepted={accepted} tick={tick}");
                }
                else QuestBattleLeave((string?)m["op"] ?? "", (string?)m["mode"] ?? "");
                break;
            case "duty-difficulty":
                Emit(DutyDifficultyHost.Handle(difficultyHost, m));
                break;
            case "duty-sync" or "duty-op":
                if (dutyHost is null) { Emit(new { type = "duty-result", ctx = (long?)m["ctx"] ?? 0, op = (string?)m["op"] ?? type, accepted = false, reason = "duty-disabled", action = "none" }); break; }
                if (expansionDuties?.Handle(m, runs, Owner, CharacterId, dutyHost.Active != null ||
                    !clientReady || deathReturning || qbInstance?.Current!=null || fields.InQuestBattle(CharacterId) ||
                    fields.InCombat(CharacterId) || fields.InCombatNow(CharacterId) ||
                    territories.Map(territory)?.Kind=="instance") is { } expansionDutyAnswer)
                {
                    Emit(expansionDutyAnswer);
                    break;
                }
                if (dutyHost.Handle(m, tick) is { } dutyAnswer) DutyAnswer(dutyAnswer);
                break;
            case "command":
                RunCommand(((string?)m["name"] ?? "").Trim().ToLowerInvariant());
                break;
            case "request":
                Request((int)m["seq"]!, (int)m["actionId"]!, (string?)m["target"]);
                break;
            case "sprint":
                Sprint((int)m["seq"]!);
                break;
            case "zonejump":
                ZoneJump((long)m["exitId"]!);
                break;
            case "confirm":
                Confirm(m);
                break;
            case "player-target":
                PlayerTarget((string?)m["target"]);
                break;
            case "item-use":
                if (e27Chocobo?.ItemUse(m, () => { try { return runs.ReadCompletedQuests(Owner, CharacterId); } catch (RuleException) { return System.Array.Empty<int>(); } }, InDuty, wantAllies, Now()) is { } e27Bird) { Emit(e27Bird); break; }   // E27 chocobo companion (summon item only; always a refusal while the spawn is OPEN; a failed snapshot = not unlocked)
                if (storeHost?.ItemUse(m) is { } storeUse) { Console.WriteLine($"TIMELINE item-use store {JsonSerializer.Serialize(storeUse, json)}"); Emit(storeUse); break; }
                ItemUse(m);
                break;
            case "status-off":
                StatusOff((int?)m["statusId"] ?? 0);
                break;
            case "cast-cancel":
            {
                var ok = fields.Present(CharacterId) && fields.WorldOf(CharacterId).CancelCastByClient(CharacterId);
                Console.WriteLine($"TIMELINE client-cast-cancel accepted={ok} hostT={Now():F3}");
                Emit(new { type = "cast-cancel-result", accepted = ok });
                break;
            }
            case "howto-seen":
                HowtoSeen((int?)m["id"] ?? -1);
                break;
            case "emote":
                Console.WriteLine($"TIMELINE emote {(int?)m["emote"]} target {(string?)m["target"]} hostT={Now():F3}");
                if (questHost is not null && questHost.OnEmote((int?)m["emote"] ?? 0, (string?)m["target"]) is { } emoteAnswer) Emit(emoteAnswer);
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
            case var grant when grant.StartsWith("grant ", StringComparison.Ordinal) || grant.StartsWith("gil ", StringComparison.Ordinal):
                if (inventory?.TestGrant(grant) is { } gain) Emit(gain);   // items lane TEST AID, never part of acceptance play
                break;
            case "recruit":
                wantAllies = true; ApplyCompanions(); Say("recruit: allies join (rules: territory-companions on)"); break;
            case var rj when rj.StartsWith("recruit ", StringComparison.Ordinal) && fields.Present(CharacterId):
            {
                // E11 field-companion-choice-v1: "recruit pld sch nin" (owner's choice of jobs; same planner rules otherwise)
                var jobs = string.Join(",", rj[8..].Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(j => j.ToUpperInvariant()));
                if (wantAllies) { wantAllies = false; ApplyCompanions(); }
                wantAllies = true;
                Command("territory-companions", new { enabled = true, jobs });
                Command("territory-auto", new { enabled = Auto });
                Say($"recruit {jobs}: allies join");
                break;
            }
            case var qc when qc.StartsWith("qb ", StringComparison.Ordinal) && qbInstance is not null:     // E27 quest-battle TEST AID (labelled)
                QuestBattleTestAid(qc);
                break;
            case var dc when dc.StartsWith("duty ", StringComparison.Ordinal) && dutyHost is not null:
                DutyTestAid(dc);
                break;
            case "blmstatus on" or "blmstatus off":     // E24 TEST AID (labelled): element orbs as Status 173-178 on/off (OF_BLM_ELEMENT_STATUS)
                BlmElementStatus = name.EndsWith("on", StringComparison.Ordinal);
                Say($"blmstatus {(BlmElementStatus ? "on" : "off")}: Astral Fire / Umbral Ice sent as Status 173-178 (TEST AID)");
                break;
            case var tl when QuestTrialIds.Count > 0 && tl.StartsWith(QuestTrial.LiftCommand, StringComparison.Ordinal):     // E26-fix: the front asks for a trial after-step move (INFERRED mechanism)
                TrialMoveInside(tl);
                break;
            case OpeningExitData.ReadyCommand when openingExit is not null:     // E26-cutflags: the front sent the accept interaction's EventFinish
                openingExit.Ready(CharacterId, territory, fields.Present(CharacterId), territories, townFeet, townFacing, tick, ArriveTravel, Say);
                break;
            case "scene on" or "scene off":     // E24 (owner, e24-dsas6): the front reports the player's cutscene start / finish
                InScene = name.EndsWith("on", StringComparison.Ordinal);
                Console.WriteLine($"SCENE hold {(InScene ? "on: the world is paused while the player watches a cutscene" : "off: the world resumes")} (tick {tick})");
                break;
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
            case "test hurt-player" when fields.Present(CharacterId):
            {
                // E20 TEST AID (labelled): the player to 20 % HP / 20 % MP so the natural regeneration (FieldWorlds.NaturalRegen) can be measured
                var w = fields.WorldOf(CharacterId);
                var me = w.Snapshot().Actors.First(x => x.Id == CharacterId);
                w.SetHealthForTestAid(CharacterId, Math.Max(1, me.MaxHealth / 5));
                w.RestoreManaFromItem(CharacterId, 0);
                Console.WriteLine($"TIMELINE test-aid {name} {CharacterId} hp {me.Health}->{Math.Max(1, me.MaxHealth / 5)} mp {me.Mana} tick={tick} hostT={Now():F3}");
                break;
            }
            case var qk when qk.StartsWith("test questkill ", StringComparison.Ordinal) && questHost is not null:
            {
                // E21 TEST AID (labelled): 'test questkill <BNpcNameId> [count]' credits quest kills as if that many monsters of that
                // BNpcName died (QuestHost.OnEnemyDefeated, the same path as a real kill), so a kill step can be passed with no combat.
                var parts = qk.Split(' ', StringSplitOptions.RemoveEmptyEntries);
                if (parts.Length < 3 || !int.TryParse(parts[2], out var bn)) { Say("test questkill <BNpcNameId> [count]"); break; }
                var count = parts.Length > 3 && int.TryParse(parts[3], out var c) ? Math.Clamp(c, 1, 20) : 1;
                for (var i = 0; i < count; i++)
                    foreach (var questUpdate in questHost.OnEnemyDefeated(bn, $"testaid-{bn}-{tick}-{i}")) Emit(questUpdate);
                Console.WriteLine($"TIMELINE test-aid {name} x{count} tick={tick}");
                break;
            }
            case "test death-return":
                // E20 TEST AID (labelled): the same request as the client's Revive dialog yes (ClientTrigger 200 arg 8)
                DeathReturn("test aid");
                break;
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
            case var sl when sl.StartsWith("setlevel ", StringComparison.Ordinal) && int.TryParse(sl[9..].Trim(), out var wantLevel):
                SetLevelTestAid(wantLevel); break;     // E19 TEST AID (labelled)
            case var tv when tv.StartsWith("travel ", StringComparison.Ordinal):
                TravelTestAid(tv); break;     // E14 TEST AID (labelled)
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
    public const double RoamRadius = 300, RoamStandOff = 18, RoamIdleSeconds = 0.5, ChainPullRadius = 75;
    /// <summary>E12 implementation_choice (original-front-roam-v1 v3): height window of the roam target search.</summary>
    public const double RoamVerticalLimit = 35;
    private (double X, double Z, string Id, long Started)? roam;
    private bool roamNative;
    private long roamPendingSince, roamPendingRetryAt;
    private long idleSince, roamProgressAt, roamIgnoredPos, roamPosQuietUntil, castPosDeferred; private double roamLastD;
    private readonly Dictionary<string, long> roamSkip = new(StringComparer.Ordinal);
    private string? roamLastId; private int roamRepeats;
    public bool Roaming => roam is not null;

    private readonly bool questRoam = Environment.GetEnvironmentVariable("OF_ROAM_QUEST") == "1";
    private bool QuestPullsOnly => a.Roam && questRoam;

    private void RoamStep()
    {
        // E22 (S152 review P16): out of combat every `untouched` entry is stale (ids are reused on respawn; e21 GLA: 7 of 7 drops in the
        // same tick as the re-engage)
        if (untouched.Count > 0 && !(fields.Present(CharacterId) && fields.InCombat(CharacterId))) untouched.Clear();
        if (!a.Roam)
        {
            // E19 (original-front-melee-close-v1, implementation_choice): a melee player closes in on its engaged monster in a fight
            // without --roam too (e18-gla: Approach was only reached with --roam, the GLA never moved and the client printed
            // the out-of-range message). Ranged jobs keep the E10 rule (approach only with --roam).
            if (!ManualPaused && Auto && clientReady && fields.Present(CharacterId) && fields.InCombat(CharacterId) && !playerDown && PlayerRange().Melee) Approach();
            else if (roam is { Id: "approach" }) StopRoam("fight over");
            return;
        }
        // E11: the human walked by itself: no automatic movement for ManualPauseSeconds
        if (ManualPaused) { if (roam is not null) StopRoam("manual walk"); idleSince = tick; outOfReachSince = tick; return; }
        if (Auto && clientReady && fields.Present(CharacterId) && fields.InCombat(CharacterId) && !playerDown) { Approach(); idleSince = tick; return; }
        var engaged = !Auto || !clientReady || !fields.Present(CharacterId) || fields.InCombat(CharacterId) || playerDown;
        if (engaged) { if (roam is not null) StopRoam("fight or paused"); idleSince = tick; return; }
        if (fields.View(Career(), tick) is not { } v) return;
        var c = Career(); var lv = TrackProgress(c)?.Level ?? 1;
        double D(double x, double z) => Math.Sqrt((x - v.Self.X) * (x - v.Self.X) + (z - v.Self.Z) * (z - v.Self.Z));
        if (roam is null)
        {
            if (tick - idleSince < RoamIdleSeconds * CombatWorld.TicksPerSecond || tick < roamPendingRetryAt) return;
            // auto-engage handles a monster it can pick (24 m, same ground, line of sight); one inside 24 m without sight is walked to
            if (EngagePickId() is not null) return;
            // E10: the whole spawn table (FieldWorlds.NearestIdleMonster), not only the 70 m interest set the view carries
            // E12: the roam search allows RoamVerticalLimit (the walk is routed; the engage itself keeps its same-ground rule).
            // e12-r1: the owner's save stands on a rise at y 95.9; every Lv3+ monster within 300 m is 20-29 m lower, so the 6 m
            // engage limit found none for 200 s
            var wanted = QuestRoam.Wanted(quests, c.ClientQuests, QuestPullsOnly);
            if (wanted is { Count: 0 }) return;
            var found = fields.NearestIdleMonster(CharacterId, lv - 3, RoamRadius, RoamVerticalLimit,
                id => roamSkip.TryGetValue(id, out var until) && until > tick, wanted);
            if (found is null && wanted is not null)
            {
                if (tick % 600 == 0) Console.WriteLine($"ROAM no eligible objective nearby in {territory}: {string.Join(",", wanted.Order())}");
                return;
            }
            if (found is not { } pick) { if (tick % 600 == 0) Console.WriteLine($"ROAM tick {tick}: no idle monster of Lv{lv - 3}+ within {RoamRadius} m"); return; }
            var d = Math.Max(0.1, D(pick.X, pick.Z));
            var so = PlayerRange().Melee ? MeleeStandOff : RoamStandOff;
            var off = d > so + 1 ? so : (d > 7 ? 6 : d / 2);
            var gx = pick.X + (v.Self.X - pick.X) / d * off; var gz = pick.Z + (v.Self.Z - pick.Z) / d * off;
            // a monster walked to twice without auto-engage picking it (no line of sight, other ground) is skipped for 60 s
            roamRepeats = pick.Id == roamLastId ? roamRepeats + 1 : 0; roamLastId = pick.Id;
            if (roamRepeats >= 2) { roamSkip[pick.Id] = tick + 60 * CombatWorld.TicksPerSecond; roamRepeats = 0; return; }
            // E11 (original-front-native-path-v1): a roam target the rules can neither route to nor walk to straight is skipped for
            // 60 s at once (the next nearest one is tried on the next tick); an approach to an engaged monster still walks straight
            if (!StartNativeMove(v, gx, pick.Y, gz, "roam", refuseUnroutable: true))
            {
                // E12: the start tile's walk graph is still being built: wait for it (retry every 0.5 s) instead of skipping
                if (navPending && (roamPendingSince == 0 || tick - roamPendingSince < RoutePendingSeconds * CombatWorld.TicksPerSecond))
                {
                    if (roamPendingSince == 0) roamPendingSince = tick;
                    roamPendingRetryAt = tick + CombatWorld.TicksPerSecond / 2;
                    roamRepeats = Math.Max(0, roamRepeats - 1);      // a wait is not a walk to it
                    return;
                }
                roamPendingSince = 0;
                roamSkip[pick.Id] = tick + 60 * CombatWorld.TicksPerSecond;
                Console.WriteLine($"TIMELINE roam-skip {pick.Id} at {d:F1} m: no route tick={tick}");
                return;
            }
            roamPendingSince = 0;
            roam = (gx, gz, pick.Id, tick); roamProgressAt = tick; roamLastD = D(gx, gz);
            Console.WriteLine($"TIMELINE roam-start to {pick.Id} '{pick.Name}' Lv{pick.Level} at {d:F1} m, stand point ({gx:F1},{gz:F1}) tick={tick} hostT={Now():F3}");
            Say($"roam: walking to {pick.Name} ({d:F0} m)");
        }
        else if (QuestPullsOnly && !fields.IsRoamTarget(CharacterId, roam.Value.Id, QuestRoam.Wanted(quests, c.ClientQuests, true)!))
        {
            StopRoam("objective no longer eligible");
            return;
        }
        WalkStep(v, c);
    }

    /// <summary>E10 (original-front-roam-v1, same switch): in a fight, when no engaged monster has been inside the player's reach
    /// (20 m, the rules' line of sight) for 2 s and the player is not casting, the human walks towards the nearest engaged monster
    /// until 16 m from it (e.g. the tank pulled it out of range). Offline study 138 Lv44: a 19 s stall with an engaged monster.</summary>
    private long outOfReachSince, approachBlockedUntil;
    // E22 (S152 review P3, implementation_choice): the 10 s approach block holds only for the monster last approached; another engaged
    // monster may be approached after ApproachDelaySeconds (a single scalar block left the player idle while a second monster stood out of reach)
    private string? approachBlockedId;
    private readonly Dictionary<string, (int Hp, long Since, double Dist)> untouched = new(StringComparer.Ordinal);
    public const double ApproachReach = 20, ApproachStandOff = 16, ApproachDelaySeconds = 0.7, UnseenDropSeconds = 5;
    private void Approach()
    {
        if (fields.View(Career(), tick) is not { } v) return;
        var w = fields.WorldOf(CharacterId);
        var snap = w.Snapshot();
        double D(double x, double z) => Math.Sqrt((x - v.Self.X) * (x - v.Self.X) + (z - v.Self.Z) * (z - v.Self.Z));
        var engaged = snap.Enemies.Where(e => e.Health > 0 && e.EnmityByActor is { Count: > 0 }).ToList();
        // E22 (S152 review P16): forget monsters that died or left the fight (stale entries kept old HP/time and could drop a re-pull early)
        if (untouched.Count > 0)
            foreach (var stale in untouched.Keys.Where(k => !engaged.Any(e => e.Id == k)).ToList()) untouched.Remove(stale);
        // an engaged monster that has not lost HP for 12 s (no party member can hit it: it cannot path to the party, or a wall the
        // rules see blocks every line; offline study 138 (-868,918) seeds 1/4: 19 s at 24.9 m, 70 s at 15.7 m) is dropped: it walks home
        bool SeenInReach(EnemySnapshot o) => D(o.Position.X, o.Position.Z) <= ApproachReach && Sees(new CombatEnemySnapshotPoint(o.Position.X, o.Position.Z, o.Position.Y));
        foreach (var e in engaged)
        {
            var de = D(e.Position.X, e.Position.Z);
            // E12 (e12-f1: a full-HP monster 1.1 m away but without the rules' line of sight, the only engaged one, held the solo
            // player idle for 14 s): one the player cannot see while nothing else is hittable is dropped after UnseenDropSeconds
            var limit = !SeenInReach(e) && !engaged.Any(o => o.Id != e.Id && SeenInReach(o)) ? UnseenDropSeconds : 12;
            // reset while it loses HP or is still closing in (a chain-pulled monster running to the party)
            if (!untouched.TryGetValue(e.Id, out var u) || u.Hp != e.Health || de < u.Dist - 2) untouched[e.Id] = (e.Health, tick, de);
            // E12 (e12-r3: full-HP monsters at 10.8-18.6 m in sight were dropped while the solo player was killing another one,
            // and the fight ended): one within the player's reach and sight is waiting its turn, not unreachable
            else if (tick - u.Since > limit * CombatWorld.TicksPerSecond && !SeenInReach(e) &&
                     fields.DisengageUnreachable(CharacterId, e.Id, tick))
            {
                untouched.Remove(e.Id);
                roamSkip[e.Id] = tick + 180 * CombatWorld.TicksPerSecond;      // not pulled again for 3 min
                // E13 (e13-r1 stall 1, MEASURED: kill and this drop in tick 5459, the engage of that tick had already been tried, next
                // try only at the 2 s out-of-combat cadence, tick 5579; E12 f2's 4.0 s = two such cycles, INFERRED): try the next engage at once
                nextEngageTick = Math.Min(nextEngageTick, tick + 1);
                Console.WriteLine($"TIMELINE disengage-unreachable {e.Id} hp {e.Health}/{e.MaxHealth} at {D(e.Position.X, e.Position.Z):F1} m tick={tick} hostT={Now():F3}");
            }
        }
        var me = snap.Actors.FirstOrDefault(x => x.Id == CharacterId);
        // E19 (original-front-melee-close-v1): a melee intent whose target is out of the client's reach is dropped (not a client refusal)
        // so the player walks in instead of waiting for a request the client never sends (e18-gla line 868 early return)
        if (me is not null && me.Cast is null && w.PendingIntent(CharacterId) is { } pend && PlayerRange().Melee && pend.TargetId is { } pt &&
            snap.Enemies.FirstOrDefault(e => e.Id == pt) is { } pe && D(pe.Position.X, pe.Position.Z) > MeleeReach + 0.5)
        {
            w.DropIntent(CharacterId, pend.Id, "out-of-reach");
            Console.WriteLine($"TIMELINE melee-intent-dropped {pend.Id} target {pt} at {D(pe.Position.X, pe.Position.Z):F1} m tick={tick} hostT={Now():F3}");
        }
        if (me is null || me.Cast is not null || w.PendingIntent(CharacterId) is not null)
        { if (roam is { Id: "approach" or "prepull" }) StopRoam("casting"); outOfReachSince = tick; approachBlockedId = null; approachBlockedUntil = 0; return; }
        if (roam is { } r && r.Id is not ("approach" or "prepull")) StopRoam("fight");
        bool Sees(CombatEnemySnapshotPoint p) => fields.Territories.TryGetValue(territory, out var ft) && ft.Map.Collision.World.HasLineOfSight(
            new Vector3((float)v.Self.X, (float)v.Self.Y + 1.6f, (float)v.Self.Z), new Vector3((float)p.X, (float)p.Y + 1.4f, (float)p.Z));
        var points = engaged.Select(e => new CombatEnemySnapshotPoint(e.Position.X, e.Position.Z, e.Position.Y)).ToList();
        var (standOff, reach, melee) = PlayerRange();
        // E15 (original-front-melee-standoff-v1): a melee player is "in reach" only inside its own action range, and closes in on the
        // engaged monster the party is fighting (its current target first), not on the nearest one 16 m short
        if (points.Count == 0 || points.Any(p => D(p.X, p.Z) <= reach && Sees(p)))
        {
            if (roam is { Id: "approach" }) { StopRoam("in reach"); approachBlockedId = null; approachBlockedUntil = 0; }
            else if (roam is { Id: "prepull" }) WalkStep(v, Career());     // E15: the pre-pull walk goes on while the last monster dies
            outOfReachSince = tick; return;
        }
        if (roam is null)
        {
            // one approach per 10 s at most: a monster still unseen after one walk (e.g. under water) is left to the party
            // E12 (e12-r3 stall 3: 3.5 s idle with the only engaged monster at 25.8 m): 0.7 s out of reach (was 2 s)
            // E15: melee re-approaches after 1.5 s (monsters move while it walks; a 10 s block left it standing out of range)
            if (tick - outOfReachSince < (melee ? 0.2 : ApproachDelaySeconds) * CombatWorld.TicksPerSecond) return;
            var pickE = engaged.OrderBy(q => D(q.Position.X, q.Position.Z)).First();
            if (!ApproachAllowed(tick, approachBlockedUntil, approachBlockedId, pickE.Id)) return;
            approachBlockedUntil = tick + (int)((melee ? 1.5 : 10) * CombatWorld.TicksPerSecond);
            approachBlockedId = pickE.Id;
            var p = new CombatEnemySnapshotPoint(pickE.Position.X, pickE.Position.Z, pickE.Position.Y);
            var d = Math.Max(0.1, D(p.X, p.Z));
            var gx = p.X + (v.Self.X - p.X) / d * standOff; var gz = p.Z + (v.Self.Z - p.Z) / d * standOff;
            if (d <= standOff + 1 && !melee) { gx = p.X; gz = p.Z; }      // in range but not seen: walk at it
            roam = (gx, gz, "approach", tick); roamProgressAt = tick; roamLastD = D(gx, gz);
            StartNativeMove(v, gx, p.Y, gz, "approach");
            Console.WriteLine($"TIMELINE roam-start approach engaged monster at {d:F1} m (none in {reach:F1} m with sight; stand-off {standOff:F1} m{(melee ? ", melee" : "")}) tick={tick} hostT={Now():F3}");
        }
        WalkStep(v, Career());
    }

    /// <summary>E22 implementation_choice: a monster the client refused to target (no request) <see cref="RefusedTargetLimit"/> times within
    /// <see cref="RefusedTargetWindowSeconds"/> is disengaged (it walks home) and skipped for 3 min, so a solo player is not held for minutes.</summary>
    public const int RefusedTargetLimit = 3; public const double RefusedTargetWindowSeconds = 40;
    private readonly Dictionary<string, List<long>> refusedTargets = new(StringComparer.Ordinal);
    private bool RefusedTargetGivesUp(string id, long now)
    {
        if (!refusedTargets.TryGetValue(id, out var list)) refusedTargets[id] = list = [];
        list.RemoveAll(t => now - t > RefusedTargetWindowSeconds * CombatWorld.TicksPerSecond);
        list.Add(now);
        if (list.Count < RefusedTargetLimit) return false;
        list.Clear();
        return true;
    }
    public bool StudyRefusedTarget(string id, long now) => RefusedTargetGivesUp(id, now);

    /// <summary>E22 (S152 review P3): the approach block applies to the same monster only; a different one is allowed at once (the 0.7 s
    /// out-of-reach delay still applies before this check).</summary>
    public static bool ApproachAllowed(long tick, long blockedUntil, string? blockedId, string candidateId) =>
        tick >= blockedUntil || blockedId is null || !string.Equals(blockedId, candidateId, StringComparison.Ordinal);

    /// <summary>E15 implementation_choice (original-front-melee-standoff-v1): the player's stand-off and "in reach" distance come from its
    /// own job's attacks (data/jobs kit rangeMeters). A job with a melee attack (rangeMeters &lt;= 3, e.g. GLA Fast Blade, MRD Heavy Swing) stands
    /// <see cref="MeleeStandOff"/> m from the monster's centre (the rules' ClientIntentRestriction allows range - 0.3 = 2.7 m for range 3) and is
    /// in reach at <see cref="MeleeReach"/> m; others keep the E10 values (stand 18 m roaming / 16 m approaching, reach 20 m).</summary>
    public const double MeleeStandOff = 2.0, MeleeReach = 2.6;
    private string? rangeJob; private (double StandOff, double Reach, bool Melee) rangeOf = (RoamStandOff, ApproachReach, false);
    private (double StandOff, double Reach, bool Melee) PlayerRange()
    {
        var job = Career().SelectedJobId;
        if (job == rangeJob) return rangeOf;
        rangeJob = job;
        rangeOf = RangeForJob(catalog, job);
        Console.WriteLine($"RANGE player job {job}: {(rangeOf.Melee ? "melee" : "ranged")} stand-off {rangeOf.StandOff} m, reach {rangeOf.Reach} m (original-front-melee-standoff-v1)");
        return rangeOf;
    }

    /// <summary>E16: the stand-off rule as a pure function (self-test checks that every ranged job keeps the E14 numbers).</summary>
    public static (double StandOff, double Reach, bool Melee) RangeForJob(SkillCatalog catalog, string job)
    {
        var ids = new HashSet<string>(StringComparer.Ordinal) { job };
        try { if (catalog.Job(job).BaseJobId is { } b) ids.Add(b); } catch (RuleException) { }
        // Combat.Gameplay is internal: read the same two gameplay numbers here (potency > 0 = attack, as Gameplay.IsAttack)
        static double Num(AbilityDefinition a, string key, double fallback) =>
            a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number && v.TryGetDouble(out var n) ? n : fallback;
        var melee = catalog.Abilities.Any(x => x.JobIds.Any(ids.Contains) && Num(x, "potency", 0) > 0 && Num(x, "rangeMeters", 25) is > 0 and <= 3);
        // rangeMeters 0 = self-centred AoE (arc.quick_nock, sch.art_of_war, whm.holy): not melee (E15 offline audit, work/e15/melee-audit.txt)
        return melee ? (MeleeStandOff, MeleeReach, true) : (ApproachStandOff, ApproachReach, false);
    }
    public (double StandOff, double Reach, bool Melee) StudyRange(string job) => RangeForJob(catalog, job);

    /// <summary>E10 stutter fix (implementation_choice): the stand point is grounded on the rules' collision
    /// (FieldTerritory.Stand) and sent once as a native client move ("moveto" -> bridge ACS 0x751 -> the client's own MoveTo: run
    /// animation, camera, its own UpdatePosition reports, which the rules take as the position). Without a ground point, or with
    /// --warp-move, the E10 rules walk with ActorSetPos snaps every 0.1 s is used.</summary>
    /// <summary>False only when <paramref name="refuseUnroutable"/> and the rules know neither a route nor a straight walk to the
    /// goal (E11, e11-c1: two roams to 67/94 m targets walked straight into terrain for 10-20 s each); nothing is sent then.</summary>
    private bool StartNativeMove(FieldWorldView v, double gx, double gyHint, double gz, string why, bool refuseUnroutable = false)
    {
        roamNative = false;
        if (!a.NativeMove || !fields.Territories.TryGetValue(territory, out var ft)) return true;
        var top = (float)Math.Max(gyHint, v.Self.Y) + 4f;
        if (FieldTerritory.Stand(ft.Map.Collision, new Vector3((float)gx, top, (float)gz)) is not { } stand) return true;
        navGoal = stand; navWhy = why; navRepaths = 0; navDetour = null; navWalkSegs = 0;
        if (Planar(stand, new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z)) > 40) fields.PrewarmWalk(CharacterId, stand);   // E22 S152 P6
        PlanNativeRoute(new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z));
        if (refuseUnroutable && navNoRoute) { if (!navPending) NavUnroutable++; return false; }
        // E22 (S152 review P1): a roam whose first leg is a segment that already failed from here is refused (e18-s152: five targets in a
        // row walked into the same ledge, 6.5 s each)
        if (refuseUnroutable && KnownBlocked(new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z), navRoute)) { NavBlockedRefusals++; return false; }
        roamNative = true;
        SendNextSegment(v);
        return true;
    }

    // ------------------------------------------------------------------ E11 item 2: MoveTo in segments (original-front-native-path-v1)
    /// <summary>implementation_choice (rule original-front-native-path-v1): the client's own MoveTo runs a straight line (e10e: 13 stops
    /// against terrain). The host plans the rules' route (FieldWorlds.FindWalkPath: walk-graph A*, turning points) and sends one
    /// MoveTo per segment, each to the furthest route point the rules' mover can walk to straight from the current position
    /// (FieldWorlds.DirectlyWalkable), the next one <see cref="SegmentAdvanceMeters"/> before the current segment's end, without a
    /// stop in between. A segment without <see cref="SegmentProgressMeters"/> of progress for <see cref="SegmentStuckSeconds"/> is
    /// "stuck": the host side-steps (a point 3 m to the left/right, alternating, that the rules can walk to) and re-plans from
    /// there; after <see cref="MaxRepaths"/> re-plans the walk ends ("stuck") and that monster is skipped for 60 s.</summary>
    public const double SegmentAdvanceMeters = 2.0, SegmentProgressMeters = 0.5, SegmentStuckSeconds = 1.5;
    public const int MaxRepaths = 3;
    private Vector3 navGoal, navSeg; private string navWhy = ""; private Vector3? navDetour;
    private readonly List<Vector3> navRoute = [];
    private int navRepaths, navWalkSegs; private bool navSideLeft; private double navSegLastD; private long navSegProgressAt;
    public int NavSegments { get; private set; }
    /// <summary>E22 (S152 review P1, implementation_choice): segments that ended "stuck" (from, to), remembered for
    /// <see cref="BlockedMemorySeconds"/> across re-plans and roam targets.</summary>
    public const double BlockedMemorySeconds = 120, BlockedFromMeters = 2.5, BlockedToMeters = 1.5;
    private readonly List<(Vector3 From, Vector3 To, long Until)> navBlocked = [];
    public int NavBlockedRefusals { get; private set; }
    public int NavSameSegmentStops { get; private set; }
    public static bool SegmentMatches(Vector3 from, Vector3 to, Vector3 bFrom, Vector3 bTo) =>
        Planar(from, bFrom) <= BlockedFromMeters && Planar(to, bTo) <= BlockedToMeters;
    private bool KnownBlocked(Vector3 here, IReadOnlyList<Vector3> route)
    {
        navBlocked.RemoveAll(b => b.Until <= tick);
        for (var k = 0; k < Math.Min(3, route.Count); k++)
            if (navBlocked.Any(b => SegmentMatches(here, route[k], b.From, b.To))) return true;
        return false;
    }
    public int NavStucks { get; private set; }
    public int NavRoutes { get; private set; }
    public int NavStraight { get; private set; }

    private bool navNoRoute, navPending, navPartial; private long navReplanAt;
    public int NavUnroutable { get; private set; }
    public int NavPartials { get; private set; }
    /// <summary>E12 (rule original-front-native-path-v2): routes across regional walk graphs. A goal off the start tile's graph gets a
    /// partial route to the reachable point nearest it; at that point's end the walk re-plans from the next tile
    /// (e11-c5: 35 roam targets at 85-280 m were skipped as "no route"). A start tile whose graph is still being flooded is
    /// "pending": the roam waits for it (up to <see cref="RoutePendingSeconds"/>) instead of skipping the target.</summary>
    public const double RoutePendingSeconds = 10;     // e12-r2: the first 140 tile graph took 6.0 s (tick 2111 -> 2472)
    private void PlanNativeRoute(Vector3 from)
    {
        navRoute.Clear(); navNoRoute = false; navPending = false; navPartial = false;
        if (fields.DirectlyWalkable(CharacterId, from, navGoal)) { navRoute.Add(navGoal); NavStraight++; return; }
        var wp = new List<Vector3>();
        var r = fields.FindWalkPathToward(CharacterId, from, navGoal, wp);
        if (r is PcbCombatGeometry.TowardResult.Full or PcbCombatGeometry.TowardResult.Partial && wp.Count > 0)
        {
            navRoute.AddRange(wp);
            navPartial = r == PcbCombatGeometry.TowardResult.Partial;
            if (!navPartial && Vector3.Distance(wp[^1], navGoal) > 0.5f) navRoute.Add(navGoal);
            NavRoutes++; if (navPartial) NavPartials++;
            Console.WriteLine($"TIMELINE move-route {navRoute.Count} points to ({navGoal.X:F1},{navGoal.Z:F1}){(navPartial ? $" partial, ends ({wp[^1].X:F1},{wp[^1].Z:F1}) {Planar(wp[^1], navGoal):F1} m short" : "")} tick={tick}");
        }
        else
        {
            navRoute.Add(navGoal);      // no known route: straight, as E10
            navNoRoute = true; navPending = r == PcbCombatGeometry.TowardResult.Pending;
            Console.WriteLine($"TIMELINE move-route none{(navPending ? " (graph pending)" : "")} (straight) to ({navGoal.X:F1},{navGoal.Z:F1}) tick={tick}");
        }
    }

    private void SendNextSegment(FieldWorldView v)
    {
        var here = new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z);
        Vector3 target;
        if (navDetour is { } det) target = det;
        else
        {
            // drop route points already behind (within the advance distance), then take the furthest one walkable straight from here
            while (navRoute.Count > 1 && Planar(here, navRoute[0]) < SegmentAdvanceMeters) navRoute.RemoveAt(0);
            var pick = 0;
            // bounded cost: at most the next 10 route points within 80 m
            for (var k = Math.Min(navRoute.Count - 1, 10); k > 0; k--)
                if (Planar(here, navRoute[k]) <= 80 && fields.DirectlyWalkable(CharacterId, here, navRoute[k])) { pick = k; break; }
            if (pick > 0) navRoute.RemoveRange(0, pick);
            target = navRoute[0];
        }
        navSeg = target; navSegLastD = Planar(here, target); navSegProgressAt = tick; NavSegments++; navWalkSegs++;
        var rot = Math.Atan2(target.X - here.X, target.Z - here.Z);
        Emit(new { type = "moveto", x = target.X, y = target.Y, z = target.Z, rot, reason = navWhy + (navDetour is not null ? " detour" : $" seg {navWalkSegs}") });
    }

    private static double Planar(Vector3 p, Vector3 q) => Math.Sqrt((p.X - q.X) * (p.X - q.X) + (p.Z - q.Z) * (p.Z - q.Z));

    /// <summary>One native walk tick: next segment near the current one's end, stuck detection on the segment, side-step and re-plan.
    /// False when the walk ended.</summary>
    private bool NativeWalkStep(FieldWorldView v, string id)
    {
        var here = new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z);
        var dseg = Planar(here, navSeg);
        var last = navDetour is null && navRoute.Count <= 1;
        if (navDetour is not null && dseg < 1.0)
        {
            navDetour = null; PlanNativeRoute(here); SendNextSegment(v); return true;
        }
        if (!last && navDetour is null && dseg < SegmentAdvanceMeters) { SendNextSegment(v); return true; }
        // E12 (original-front-native-path-v2): the end of a partial route: re-plan from here on the next tile's graph (wait while it
        // is being built; the roam's 40 s limit bounds the wait)
        if (last && navPartial && navDetour is null && dseg < SegmentAdvanceMeters)
        {
            navSegProgressAt = tick;
            if (tick < navReplanAt) return true;
            var seg = navSeg;
            PlanNativeRoute(here);
            if (navPending) { navRoute.Clear(); navRoute.Add(seg); navPartial = true; navReplanAt = tick + CombatWorld.TicksPerSecond / 2; return true; }
            SendNextSegment(v); return true;
        }
        if (dseg < navSegLastD - SegmentProgressMeters) { navSegLastD = dseg; navSegProgressAt = tick; return true; }
        if (tick - navSegProgressAt <= SegmentStuckSeconds * CombatWorld.TicksPerSecond) return true;
        NavStucks++;
        Console.WriteLine($"TIMELINE move-stuck seg to ({navSeg.X:F1},{navSeg.Z:F1}) {dseg:F1} m left, repath {navRepaths + 1}/{MaxRepaths} tick={tick} hostT={Now():F3}");
        navBlocked.RemoveAll(b => b.Until <= tick);
        navBlocked.Add((here, navSeg, tick + (long)(BlockedMemorySeconds * CombatWorld.TicksPerSecond)));
        if (++navRepaths > MaxRepaths) { roamSkip[id] = tick + 60 * CombatWorld.TicksPerSecond; StopRoam("stuck"); return false; }
        var blockedSeg = navSeg;
        // side-step: 3 m perpendicular to the blocked segment (alternating sides), if the rules can walk there; then re-plan
        var dir = Vector3.Normalize(new Vector3(navSeg.X - here.X, 0, navSeg.Z - here.Z) + new Vector3(1e-4f, 0, 0));
        navDetour = null;
        for (var side = 0; side < 2 && navDetour is null; side++)
        {
            navSideLeft = !navSideLeft;
            var perp = navSideLeft ? new Vector3(-dir.Z, 0, dir.X) : new Vector3(dir.Z, 0, -dir.X);
            var cand = here + perp * 3f - dir * 1f;
            if (fields.Territories.TryGetValue(territory, out var ft) &&
                FieldTerritory.Stand(ft.Map.Collision, cand + new Vector3(0, 3, 0)) is { } st && fields.DirectlyWalkable(CharacterId, here, st))
                navDetour = st;
        }
        if (navDetour is null)
        {
            PlanNativeRoute(here);
            // E22 (S152 review P1): no side-step and the re-plan starts with the segment that just failed: stop now instead of re-sending it
            if (navRoute.Count > 0 && KnownBlocked(here, navRoute) && Planar(navRoute[0], blockedSeg) <= BlockedToMeters)
            {
                NavSameSegmentStops++;
                Console.WriteLine($"TIMELINE move-stuck same segment after re-plan, stop tick={tick}");
                roamSkip[id] = tick + 60 * CombatWorld.TicksPerSecond; StopRoam("stuck"); return false;
            }
        }
        SendNextSegment(v);
        return true;
    }

    private void WalkStep(FieldWorldView v, Career c)
    {
        double D(double x, double z) => Math.Sqrt((x - v.Self.X) * (x - v.Self.X) + (z - v.Self.Z) * (z - v.Self.Z));
        var (tx, tz, id, started) = roam!.Value;
        var left = D(tx, tz);
        if (left < (roamNative ? 1.5 : 1.0)) { StopRoam("arrived"); return; }
        if (tick - started > 40 * CombatWorld.TicksPerSecond) { roamSkip[id] = tick + 60 * CombatWorld.TicksPerSecond; StopRoam("timeout"); return; }
        // E11: a native walk judges progress per segment (a detour moves away from the goal for a while)
        if (roamNative) { NativeWalkStep(v, id); return; }
        if (left < roamLastD - 0.5) { roamLastD = left; roamProgressAt = tick; }
        else if (tick - roamProgressAt > 2 * CombatWorld.TicksPerSecond) { roamSkip[id] = tick + 60 * CombatWorld.TicksPerSecond; StopRoam("stuck"); return; }
        try
        {
            fields.Command(c, Op("roam"), "move", JsonSerializer.SerializeToElement(new { x = (tx - v.Self.X) / left, z = (tz - v.Self.Z) / left }), tick, out _);
        }
        catch (RuleException e) { StopRoam("move refused " + e.Code); return; }
        if (tick % 6 == 0) Emit(new { type = "warp", x = v.Self.X, y = v.Self.Y, z = v.Self.Z, rot = v.Self.Facing, reason = "roam" });
    }

    private readonly record struct CombatEnemySnapshotPoint(double X, double Z, double Y);

    /// <summary>E10 (rule original-front-chain-pull-v1, E11 v2: radius 50 -> 75 m, e11-c1: the 118 s fight ended when 50 m ran dry), implementation_choice, with --roam: when the last engaged monster is below 50%
    /// HP, the next idle monster of level L-3+ within ChainPullRadius 75 m (same ground, the rules' line of sight from the player) is engaged:
    /// a far one (>24 m) at once, a near one when the last is below half HP; engaged monsters nobody hit for 4 s do not count; at most
    /// 3 engaged; a monster dropped as unreachable is not pulled for 3 min. It
    /// becomes the player's target, so the next hardcast has a target that lives long enough and the fight continues. Offline
    /// study 138 Lv44 seed 3: every stall of 3-6 s was the party finishing one monster while elemental-overkill-guard-v2 held
    /// the player's hardcast.</summary>
    private long nextChainAt;
    // E11: a monster the chain pull cannot take now (no line of sight, or beyond the leash reach) is skipped by the chain pull only;
    // the shared roamSkip hid those same monsters from the walk to the next pack after the fight (e11-c2..c4: 94-100 s fights)
    private readonly Dictionary<string, long> chainSkip = new(StringComparer.Ordinal);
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
        var c = Career(); var lv = TrackProgress(c)?.Level ?? 1;
        var found = fields.NearestIdleMonster(CharacterId, lv - 3, ChainPullRadius, FieldWorlds.EngageVerticalLimit,
            id => roamSkip.TryGetValue(id, out var until) && until > tick || chainSkip.TryGetValue(id, out var cu) && cu > tick);
        if (found is not { } pick) { ChainWhy("no idle Lv" + (lv - 3) + "+ monster within " + ChainPullRadius + " m", live); PrePull(v, lv, live); return; }
        var d = Math.Sqrt((pick.X - v.Self.X) * (pick.X - v.Self.X) + (pick.Z - v.Self.Z) * (pick.Z - v.Self.Z));
        // a near one is pulled when the last engaged monster is below half HP; a far one (it needs time to run in) at once
        if (live.Count == 1 && d <= 24 && live[0].Health > live[0].MaxHealth * 0.5) { ChainWhy($"near {pick.Id} at {d:F1} m waits for the last below half HP", live); return; }
        if (engagedAll.Count == 0) return;      // nothing engaged: auto-engage / roaming
        // the same line of sight the engage pick and the rules use; one without it is skipped for 60 s
        if (fields.Territories.TryGetValue(territory, out var ft) && !ft.Map.Collision.World.HasLineOfSight(
                new Vector3((float)v.Self.X, (float)v.Self.Y + 1.6f, (float)v.Self.Z), new Vector3((float)pick.X, (float)pick.Y + 1.4f, (float)pick.Z)))
        { chainSkip[pick.Id] = tick + 60 * CombatWorld.TicksPerSecond; ChainWhy($"no line of sight to {pick.Id} at {d:F1} m", live); PrePull(v, lv, live); return; }
        if (!fields.EngageFar(CharacterId, pick.Id, tick)) { chainSkip[pick.Id] = tick + 60 * CombatWorld.TicksPerSecond; ChainWhy($"EngageFar refused {pick.Id} at {d:F1} m", live); PrePull(v, lv, live); return; }
        nextChainAt = tick + 3 * CombatWorld.TicksPerSecond;
        Console.WriteLine($"TIMELINE chain-pull {pick.Id} '{pick.Name}' Lv{pick.Level} at {d:F1} m (hittable {live.Count}, engaged {engagedAll.Count}) tick={tick} hostT={Now():F3}");
    }

    /// <summary>E15 implementation_choice (original-front-chain-pull-v3 "pre-pull walk"): E13/E14 S152 stalls (6.2-8.6 s) were all the walk to
    /// the next pack after the last kill (44-47 m) because no pack was in the chain pull's 75 m line of sight from where the party stood.
    /// When the last hittable monster is below half HP (or none is left) and the chain pull finds nothing it can engage from here, the player
    /// already starts walking (native MoveTo) towards the nearest idle pack of level L-3+ within the roam radius, stopping the roam stand-off
    /// short; never while casting or with a queued action (the front stops the move for a queued action). The chain pull keeps running every
    /// 0.5 s while walking and engages the pack as soon as it is in line of sight; the companions follow in formation.</summary>
    private long chainWhyAt;
    /// <summary>E15 diagnosis: why the chain pull did not pull while at most one hittable monster is left (throttled to one line per 2 s).</summary>
    private void ChainWhy(string why, List<EnemySnapshot> live)
    {
        if (live.Count > 1 || tick < chainWhyAt) return;
        chainWhyAt = tick + 2 * CombatWorld.TicksPerSecond;
        Console.WriteLine($"TIMELINE chain-none {why} (hittable {live.Count}) tick={tick} hostT={Now():F3}");
    }
    private long prePullBlockedUntil;
    private void PrePull(FieldWorldView v, int lv, List<EnemySnapshot> live)
    {
        if (roam is not null || tick < prePullBlockedUntil || Environment.GetEnvironmentVariable("OF_PREPULL") != "1") return;   // E15: opt-in (OF_PREPULL=1) until an S152 A/B run exists
        if (live.Count > 1 || live.Count == 1 && live[0].Health > live[0].MaxHealth * 0.5) return;
        var w = fields.WorldOf(CharacterId);
        var me = w.Snapshot().Actors.FirstOrDefault(x => x.Id == CharacterId);
        if (me is null || me.Cast is not null || w.PendingIntent(CharacterId) is not null) return;
        prePullBlockedUntil = tick + 3 * CombatWorld.TicksPerSecond;
        var found = fields.NearestIdleMonster(CharacterId, lv - 3, RoamRadius, RoamVerticalLimit,
            id => roamSkip.TryGetValue(id, out var until) && until > tick);
        if (found is not { } pick) return;
        double D(double x, double z) => Math.Sqrt((x - v.Self.X) * (x - v.Self.X) + (z - v.Self.Z) * (z - v.Self.Z));
        var d = Math.Max(0.1, D(pick.X, pick.Z));
        var so = PlayerRange().Melee ? MeleeStandOff : RoamStandOff;
        if (d <= so + 4) return;
        var gx = pick.X + (v.Self.X - pick.X) / d * so; var gz = pick.Z + (v.Self.Z - pick.Z) / d * so;
        if (!StartNativeMove(v, gx, pick.Y, gz, "prepull", refuseUnroutable: true)) return;
        roam = (gx, gz, "prepull", tick); roamProgressAt = tick; roamLastD = D(gx, gz);
        Console.WriteLine($"TIMELINE prepull-start to {pick.Id} '{pick.Name}' Lv{pick.Level} at {d:F1} m (hittable {live.Count}{(live.Count == 1 ? $" at {100.0 * live[0].Health / Math.Max(1, live[0].MaxHealth):F0}%" : "")}) tick={tick} hostT={Now():F3}");
    }

    private void StopRoam(string why)
    {
        if (roam is null) return;
        roam = null; idleSince = tick;
        if (roamNative)
        {
            // the client already stands where it reports; no snap (and no quiet window: its reports are the truth)
            roamNative = false;
            moveStopSettleUntil = tick + (long)(MoveStopSettleSeconds * CombatWorld.TicksPerSecond);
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

    // ------------------------------------------------------------------ E19: client requests (CT 3 / 104 / 105 / 306 / 500, 473 type 2)
    /// <summary>E19 (rule original-front-player-target-v1, implementation_choice): the human's own target choice (client CT 3 SetTarget,
    /// MEASURED 0x5ed46d, forwarded by the front only when it differs from the target the auto-cast itself queued) becomes the player's
    /// preferred target (CombatWorld.SetTarget): the next decisions aim at it while it lives. A non-enemy or dead target is ignored.</summary>
    /// <summary>E19 (owner session play-1796683808: all 10 Tab choices refused invalid-living-target, the monster was still idle):
    /// the client's hard target (CT 3) goes through the field 'territory-target' command (engages an idle monster, then SetTarget) and
    /// is kept as the player's choice: auto-engage picks it first while it lives (player-choice-target-v1, implementation_choice).</summary>
    private string? playerChoice;
    private void PlayerTarget(string? target)
    {
        playerChoice = target;
        if (!fields.Present(CharacterId) || target is null) return;
        string why;
        try
        {
            var ok = fields.Command(Career(), Op("target"), "territory-target", JsonSerializer.SerializeToElement(new { targetId = target }), tick, out var r);
            why = $"command ok={ok} {JsonSerializer.Serialize(r, json)}";
        }
        catch (RuleException e) { why = "refused " + e.Code; }
        var w = fields.WorldOf(CharacterId);
        if (w.TargetOf(CharacterId) != target && w.Snapshot().Enemies.Any(e => e.Id == target && e.Health > 0)) w.SetTarget(CharacterId, target);
        Console.WriteLine($"TIMELINE player-target {target} now={w.TargetOf(CharacterId)} {why} hostT={Now():F3}");
    }

    private void StatusOff(int statusId)
    {
        var n = 0;
        if (fields.Present(CharacterId)) n = fields.WorldOf(CharacterId).RemoveStatusByClient(CharacterId, statusId);
        if (eventStatuses.TryGetValue(CharacterId, out var d) && d.Remove(statusId)) n++;
        shownStatus.Remove(CharacterId);
        Console.WriteLine($"TIMELINE status-off {statusId} removed={n} hostT={Now():F3}");
        Emit(new { type = "status-off-result", statusId, removed = n });
    }

    // HowTo (active help) ids the client reported as shown (CT 306), per character, in <state>/howto-seen.json (E19; replaces the blanket
    // --howto-seen 1 so a new character gets each TC guide once)
    private Dictionary<string, SortedSet<int>>? howto;
    private string HowtoPath => Path.Combine(a.StateDir, "howto-seen.json");
    private Dictionary<string, SortedSet<int>> HowtoAll()
    {
        if (howto is not null) return howto;
        howto = new(StringComparer.Ordinal);
        try
        {
            if (File.Exists(HowtoPath) && JsonSerializer.Deserialize<Dictionary<string, int[]>>(File.ReadAllText(HowtoPath)) is { } saved)
                foreach (var (k, v) in saved) howto[k] = new SortedSet<int>(v);
        }
        catch (Exception e) when (e is IOException or JsonException) { Console.WriteLine("HOWTO seen file unreadable: " + e.Message); }
        return howto;
    }
    private int[] HowtoSeenList() => HowtoAll().TryGetValue(CharacterId ?? "", out var s) ? s.ToArray() : [];
    private void HowtoSeen(int id)
    {
        if (id < 0 || id >= 37 * 8 || CharacterId is null) return;
        var all = HowtoAll();
        if (!all.TryGetValue(CharacterId, out var set)) all[CharacterId] = set = [];
        if (!set.Add(id)) return;
        try { File.WriteAllText(HowtoPath, JsonSerializer.Serialize(all.ToDictionary(k => k.Key, k => k.Value.ToArray()))); }
        catch (IOException e) { Console.WriteLine("HOWTO seen save failed: " + e.Message); }
        Console.WriteLine($"HOWTO seen {id} stored for {CharacterId} ({set.Count} ids)");
    }

    /// <summary>E19 item use (client ActionRequest 473 type 2, MEASURED sender 0x8999af): TC ItemAction of the item
    /// (data/original-client/items/item-actions.json from the local Item/ItemAction sheets): 847 HP potion (% of max HP, capped), 848 MP
    /// potion (INFERRED same layout), 844 food (Status 進食 48 for the row's seconds; the food's stat bonus is NOT applied: gap). One item is
    /// used up from the client's container/slot; the item's own recast (Item.Cooldowns seconds) is kept per ItemAction type.</summary>
    private Dictionary<int, JsonElement>? itemActions;
    private readonly Dictionary<int, double> itemReadyAt = [];
    private void ItemUse(JsonObject m)
    {
        var seq = (int?)m["seq"] ?? 0; var raw = (int?)m["item"] ?? 0; var item = raw % 1_000_000; var hq = raw >= 1_000_000 || ((bool?)m["hq"] ?? false);
        var c = (int?)m["c"] ?? -1; var s = (int?)m["s"] ?? -1; var ctx = (long?)m["ctx"] ?? 0;
        if (itemActions is null)
        {
            itemActions = [];
            var path = Path.Combine(a.ProjectRoot, "data", "original-client", "items", "item-actions.json");
            if (File.Exists(path))
                foreach (var p in JsonDocument.Parse(File.ReadAllText(path)).RootElement.GetProperty("items").EnumerateObject())
                    itemActions[int.Parse(p.Name)] = p.Value.Clone();
        }
        object Refuse(string why) { Console.WriteLine($"TIMELINE item-use seq={seq} item={item} refused {why}"); return new { type = "item-result", seq, item, hq, accepted = false, reason = why }; }
        if (!itemActions.TryGetValue(item, out var ia)) { Emit(Refuse("no-item-action")); return; }
        var type = ia.GetProperty("type").GetInt32();
        var data = (hq ? ia.GetProperty("hq") : ia.GetProperty("nq")).EnumerateArray().Select(x => x.GetInt32()).ToArray();
        var recast = ia.GetProperty("recastSeconds").GetDouble();
        var now = Now();
        if (itemReadyAt.TryGetValue(type, out var ready) && now < ready) { Emit(Refuse($"recast {ready - now:F1} s")); return; }
        if (InDuty && type == 844) { Emit(Refuse("in-duty")); return; }
        if (inventory is null) { Emit(Refuse("no-inventory")); return; }
        var present = fields.Present(CharacterId);
        var me = present ? fields.WorldOf(CharacterId).Snapshot().Actors.FirstOrDefault(x => x.Id == CharacterId) : null;
        if (me is { Health: <= 0 }) { Emit(Refuse("dead")); return; }
        var inv = inventory.Consume(ctx, c, s, item);
        var invEl = JsonSerializer.SerializeToElement(inv, json);
        if (!invEl.GetProperty("accepted").GetBoolean()) { Emit(Refuse("inventory " + invEl.GetProperty("reason").GetString())); return; }
        int amount = 0, statusId = 0, param = 0; double seconds = 0;
        if (type is 847 or 848 && me is not null)
        {
            var max = type == 847 ? me.MaxHealth : me.MaxMana;
            var want = Math.Min(max * data[0] / 100, data[1]);
            amount = type == 847 ? fields.WorldOf(CharacterId).RestoreHealthFromItem(CharacterId, want) : fields.WorldOf(CharacterId).RestoreManaFromItem(CharacterId, want);
        }
        else if (type == 844)
        {
            statusId = data[0]; seconds = data[2]; param = data[1];   // ItemAction 844 Data: Status, ItemFood row (status param, SHEET), seconds
            if (present)
            {   // E20 (owner photo 2026-12-08, item 4650): eating again while 進食 is active extends it, never past 2x the item duration
                // from now (the tooltip's 60 min for a 30 min food). implementation_choice: the base is the remaining time of the same status.
                var tick = fields.WorldOf(CharacterId).Tick; var add = (long)(seconds * CombatWorld.TicksPerSecond);
                var baseTick = eventStatuses.TryGetValue(CharacterId, out var cur) && cur.TryGetValue(statusId, out var old) && old.Until > tick ? old.Until : tick;
                AddEventStatus(CharacterId, statusId, Math.Min(baseTick + add, tick + 2 * add), CharacterId);
                foodRow = param; foodHq = hq;
            }
        }
        if (recast > 0) itemReadyAt[type] = now + recast;
        Console.WriteLine($"TIMELINE item-use seq={seq} item={item} hq={hq} type={type} amount={amount} status={statusId} {seconds}s recast={recast}s from {c}/{s} hostT={now:F3}");
        Emit(new { type = "item-result", seq, item, hq, accepted = true, actionType = type, amount, statusId, param, seconds, recastSeconds = recast, inv });
    }

    private InventoryOutcome ChangeSoulCrystal(InventoryRequest request)
    {
        var preview = runs.PreviewSoulChange(Owner, CharacterId, request, InDuty || fields.InCombat(CharacterId));
        if (!preview.Result.Accepted) return preview;
        var present = fields.Present(CharacterId);
        InventoryOutcome result;
        if (present) fields.Leave(CharacterId, "class-change", tick);
        try { result = runs.InventoryOperate(Op("soul-change"), request); }
        finally
        {
            if (present) { fields.Resume(runs.GetCharacter(Owner, CharacterId), tick); ApplyCompanions(); }
        }
        if (result.Result.Accepted)
        {
            Emit(new { type = "class-change", jobId = result.Job, level = result.Level });
            EmitEntered("zone");
        }
        else Say("soul change refused: " + result.Result.Reason);
        return result;
    }

    /// <summary>E21 class change by weapon (scope E): only to an unlocked class, never in combat or a duty. The field run ends and restarts
    /// on the new class at the same spot (the run is tied to its job), the career's selected job changes (RunService.SelectJob), and the
    /// client is re-zoned in place: no analysed packet writes the displayed actor's ClassJob in session (work/lane-gauges gauge-wire.md 694),
    /// so the new PlayerSpawn carries the class (implementation_choice, labelled). A 'class-change' message lets the front update its state.</summary>
    private bool ChangeClassByWeapon(string job)
    {
        if (InDuty || fields.InCombat(CharacterId)) return false;
        var inField = fields.Present(CharacterId);
        try
        {
            if (inField) fields.Leave(CharacterId, "class-change", tick);
            runs.SelectJob(Op("class-change"), job);
        }
        catch (RuleException e) { Say("class change refused: " + e.Code); if (inField) fields.Resume(runs.GetCharacter(Owner, CharacterId), tick); return false; }
        if (inField) { fields.Resume(runs.GetCharacter(Owner, CharacterId), tick); ApplyCompanions(); }
        var c = Career();
        var level = TrackProgress(c,job)?.Level ?? 1;
        Console.WriteLine($"TIMELINE class-change {job} Lv{level} (weapon)");
        Emit(new { type = "class-change", jobId = job, level });
        EmitEntered("zone");
        return true;
    }

    /// <summary>
    /// E21 TEST AID (labelled; click-test launcher work/e21/Play-ClickTest.cmd, experiment saves only): OF_PREGRANT="grant 4551 5;gil 50000;
    /// setlevel 15;guildjoin 65718" runs once per selected character per host process, before it enters its territory. guildjoin completes a
    /// class-guild quest through the normal rules (unlocks that class); the rest are the existing test aids.
    /// </summary>
    private readonly HashSet<string> preGranted = new(StringComparer.Ordinal);
    private QuestCatalog? quests;
    private void PreGrant(string id)
    {
        if (Environment.GetEnvironmentVariable("OF_PREGRANT") is not { Length: > 0 } list || !preGranted.Add(id)) return;
        if (!a.StateDir.Replace('\\', '/').Contains("/state/original-client-runs/", StringComparison.Ordinal)) { Say("TEST AID OF_PREGRANT refused: only for state/original-client-runs/<name>"); return; }
        foreach (var cmd in list.Split(';', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
        {
            Console.WriteLine($"TEST AID OF_PREGRANT {id}: {cmd}");
            try
            {
                if (cmd.StartsWith("setlevel ", StringComparison.Ordinal) && int.TryParse(cmd[9..], out var lv)) SetLevelTestAid(lv);
                else if (cmd.StartsWith("guildjoin ", StringComparison.Ordinal) && int.TryParse(cmd[10..], out var gq) && quests?.Find(gq) is { } gd)
                    Console.WriteLine($"TEST AID OF_PREGRANT guildjoin {gq}: {(runs.QuestComplete(Op("pregrant-guild"), gq, gd.IssuerNpc, 0).Accepted ? "joined" : "refused")}");
                else if (inventory?.TestGrant(cmd) is { } gain) Emit(gain);
            }
            catch (Exception e) when (e is RuleException or ArgumentException or InvalidOperationException) { Console.WriteLine($"TEST AID OF_PREGRANT {cmd} failed: {e.Message}"); }
        }
    }

    /// <summary>E19 TEST AID (labelled; experiment saves only): 'setlevel N' raises the selected job to level N in session (career EXP grant
    /// outside the field run, the run restarted at the same spot); the diff then sends the level message (UpdateClassInfo, traits).</summary>
    private void SetLevelTestAid(int level)
    {
        if (!a.StateDir.Replace('\\', '/').Contains("/state/original-client-runs/", StringComparison.Ordinal)) { Say("TEST AID setlevel refused: only for state/original-client-runs/<name>"); return; }
        var c = Career(); var job = c.SelectedJobId;
        var p = TrackProgress(c,job);
        var from = p?.Level ?? 1; long need = 0;
        for (var l = from; l < Math.Min(level, 100); l++) need += RunService.CareerExperienceToNext(l);
        need -= p?.Experience ?? 0;
        if (need <= 0) { Say($"TEST AID setlevel {level}: already Lv{from}"); return; }
        var inField = fields.Present(CharacterId);
        if (inField) fields.Leave(CharacterId, "test-setlevel", tick);
        runs.GrantCareerExperience(Op("test-setlevel"), job, need);
        if (inField) { fields.Resume(runs.GetCharacter(Owner, CharacterId), tick); ApplyCompanions(); }
        var after = TrackProgress(Career(),job)?.Level ?? from;
        Console.WriteLine($"TEST LEVEL setlevel {job} {from} -> {after} (TEST AID)");
        Say($"TEST AID setlevel {job} Lv{from} -> Lv{after}");
    }

    // ------------------------------------------------------------------ E18 衝刺 (Sprint, Action 3 / GeneralAction 4)
    // TC Action 3 衝刺: Recast100ms 600 -> 60 s; GeneralAction 4 text: 10 s in combat, 20 s out of combat (TC text, the
    // sheets have no duration column). Status 50 衝刺 param 30: REF-unverified (Kawari Sprint_00003.lua + its retail capture).
    // implementation_choice: allowed wherever the character stands (field or town), never during a duty; the front applies the status.
    public const int SprintAction = 3, SprintStatus = 50, SprintParam = 30;
    public const double SprintCombatSeconds = 10, SprintIdleSeconds = 20;
    private double sprintReadyAt;
    public const double SprintRecastSeconds = 60.0;   // TC Action 3 Cast100ms @0x14 = 0, Recast100ms @0x16 = 600 (read E18 via local_excel)

    private void Sprint(int seq)
    {
        var now = Now();
        var combat = fields.Present(CharacterId) && fields.InCombat(CharacterId);
        string? refuse = InDuty && (!InDutyWorld || !clientReady || InScene || playerDown) ? "in-duty" : now < sprintReadyAt ? $"recast {sprintReadyAt - now:F1} s" : null;
        if (refuse is not null)
        {
            Console.WriteLine($"TIMELINE sprint seq={seq} refused {refuse} hostT={now:F3}");
            Emit(new { type = "sprint-result", seq, accepted = false, reason = refuse });
            return;
        }
        var seconds = combat ? SprintCombatSeconds : SprintIdleSeconds;
        sprintReadyAt = now + SprintRecastSeconds;
        Console.WriteLine($"TIMELINE sprint seq={seq} accepted status={SprintStatus} param={SprintParam} seconds={seconds} recast={SprintRecastSeconds} combat={combat} hostT={now:F3}");
        Emit(new { type = "sprint-result", seq, accepted = true, statusId = SprintStatus, param = SprintParam, seconds, recastSeconds = SprintRecastSeconds,
            why = combat ? "in combat (10 s)" : "out of combat (20 s)" });
    }

    private void Request(int seq, int actionId, string? target)
    {
        if (!TryPlayerAbility(actionId, out var ability))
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
        if (!fields.Present(CharacterId) || !TryPlayerAbility(actionId, out var ability))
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
            if (exit is null) { if (!TravelZoneJump(exitId)) Say($"zonejump {exitId}: not an exit of {territory}"); return; }
            // Put the human inside the box; the normal per-tick exit rule performs the transfer.
            fields.SyncClientPosition(CharacterId, exit.Matrix.Translation - new Vector3(0, 0.9f, 0), townFacing);
            return;
        }
        if (territories.Maps.TryGetValue(territory, out var town) && town.Exits.FirstOrDefault(e => e.InstanceId == exitId) is { } texit)
            TownExit(texit);
        else TravelZoneJump(exitId);
    }

    /// <summary>E14: a client 527 for an exit the field/town exit rules do not know goes to the travel lane's zone-line table
    /// (data/original-client/travel/zone-lines.json). False when there is no travel host or the rules refused it.</summary>
    private bool TravelZoneJump(long exitId)
    {
        if (travelHost is null) return false;
        var req = new JsonObject { ["type"] = "travel-op", ["ctx"] = 0L, ["op"] = "zone-line", ["exitId"] = exitId };
        var before = Career().TownLocation;
        if (travelHost.Handle(req) is not { } ans) return false;
        Emit(ans);
        Console.WriteLine($"TRAVEL zonejump {exitId} -> {JsonSerializer.Serialize(ans, json)}");
        var e = JsonSerializer.SerializeToElement(ans, json);
        if (!e.TryGetProperty("accepted", out var acc) || acc.ValueKind != JsonValueKind.True) return false;
        ArriveIfMoved(ans, "client zonejump", true, before);
        return true;
    }

    /// <summary>E28 event-abort-cleanup: HOLD diagnostics after 30 s, then every 60 s (log only; the release stays the front's `ready`).</summary>
    private static readonly long HoldReportTicks = 30L * CombatWorld.TicksPerSecond, HoldRepeatTicks = 60L * CombatWorld.TicksPerSecond;

    /// <summary>E28 event-abort-cleanup (work/e28/specs/event-abort-cleanup.md section 4): the front closed an event the client may still hold.
    /// Logged; death / prompt-timeout / command also end a cutscene hold (zone and late are covered by ZoneChanged). The quest log is never
    /// changed, credited or refunded. An unknown reason is logged and ignored.</summary>
    private void EventAbortReport(JsonObject m)
    {
        var reason = (string?)m["reason"] ?? "";
        // numbers read through their JSON text: an in-process JsonObject built with int values cannot be cast to long (self-test)
        static long? Num(JsonNode? n) => n is not null && long.TryParse(n.ToJsonString(), out var v) ? v : null;
        var handler = Num(m["handler"]) ?? 0;
        string N(string k) => m[k] is { } v ? v.ToJsonString() : "-";
        if (!EventAbort.Reasons.Contains(reason))
        {
            Console.WriteLine($"EVENT abort with unknown reason '{reason}' handler {handler:x}: ignored (tick {tick})");
            return;
        }
        lastEventAbort = $"{reason} {handler:x}";
        Console.WriteLine($"EVENT abort quest {N("questId")} handler {handler:x} scene {N("scene")} status {(Num(m["status"]) is { } st ? st.ToString("x") : "-")} reason {reason} (tick {tick})");
        if (EventAbort.EndsScene.Contains(reason) && InScene)
        {
            InScene = false;
            Console.WriteLine($"SCENE hold off: event abort {reason} (the front closed the cutscene) (tick {tick})");
        }
        if (reason == "zone" && openingExit is not null) Console.WriteLine($"EVENT abort zone with opening exit present: logged only (OPEN whether to release; login repair exists) (tick {tick})");
    }

    // ------------------------------------------------------------------------------------------------ tick + diff
    public void Tick()
    {
        tick++;
        questHost?.Batch?.CheckPending();
        // E23 raise prompt: the rules keep the player down until the client answers (CT 200 {5} accept / CT 205 or expiry decline)
        if (RaisePrompt && fields.Present(CharacterId)) fields.WorldOf(CharacterId).RaiseNeedsAccept.Add(CharacterId);
        if (InDuty && !InDutyWorld)
        {
            if (!dutyHeldLogged) { dutyHeldLogged = true; Console.WriteLine($"HOLD field world: in duty {dutyHost!.Active!.Duty.Cfc} (tick {tick})"); }
            return;
        }
        if (dutyHeldLogged) { dutyHeldLogged = false; Console.WriteLine($"HOLD released: duty over (tick {tick})"); }
        if (!clientReady && fields.Present(CharacterId))
        {
            // E8 (e8a/e8b/e8c, implementation_choice): while the client is still loading (no FinishZoning yet) the field is held:
            // no monster moves, aggroes or hits the player and the rules decide nothing. e8b: monsters at the arrival hit the
            // loading player to 490/2970 HP and the first queue was refused (「目前狀態無法使用。」); e8c: the client took 46 s to
            // load and the whole fight was over before it could see it. Spawns and the party still go out (Diff).
            if (!heldLogged) { heldLogged = true; heldSinceTick = tick; Console.WriteLine($"HOLD field until the client is ready (tick {tick})"); }
            else if (tick - heldSinceTick is var waited && waited >= HoldReportTicks && (waited - HoldReportTicks) % HoldRepeatTicks == 0)
                Console.WriteLine($"HOLD still waiting for the client after {waited / CombatWorld.TicksPerSecond} s (last event-abort: {lastEventAbort})");   // E28: diagnostics only
            if (tick % 2 == 0) Diff();
            return;
        }
        if (heldLogged && clientReady) { heldLogged = false; Console.WriteLine($"HOLD released: client ready (tick {tick})"); }
        if (InScene && fields.Present(CharacterId))
        {
            // E24 (owner, e24-dsas6): while the single player watches a cutscene nobody acts: no monster AI or aggro, no companion or
            // player casts, auto-attacks, DoT ticks, GCD / cooldown or status timers (the world tick does not advance). The duty
            // timer is the client's own and keeps running (original). implementation_choice for the whole-world pause (one player).
            if (tick % 2 == 0) Diff();
            return;
        }
        fields.Tick(tick);
        questHost?.ObserveMoogleEscort();
        if (dutyHost is not null) DutyWorldTick();
        if (qbInstance is not null) QuestBattleInstanceTick();     // E27 quest-battle (OF_QUEST_BATTLE=instance only)
        if (fields.Present(CharacterId))
        {
            var now = fields.TerritoryOf(CharacterId)!.Value;
            if (now != territory) { territory = now; InScene = false; LeaveParty("left the territory"); ZoneChanged(); }   // E24: a missed 'scene off' never outlives the zone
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
        // E12 (rule original-front-continuity-v1, implementation_choice; e12-r3 stalls 1-4): right after the last engaged monster
        // dies the next engage is tried at once (it waited for the 2 s cadence), and in a fight where the player has no living
        // target (a monster that aggroed by itself; the last target died) a target is picked every 0.5 s
        var present = fields.Present(CharacterId);
        var inCombat = present && fields.InCombat(CharacterId);
        if (wasInCombat && !inCombat) { nextEngageTick = tick; combatEndedAt = tick; }
        // travel lane (E14 merge): the client dismounts itself on entering combat; the rules state follows (passengers released)
        if (inCombat && !wasInCombat && travelHost?.OnCombatStarted() is { } travelUpdate) Emit(travelUpdate);
        wasInCombat = inCombat;
        // E19 (owner session: auto-engage pulled a monster under the flying player and the rules force-dismounted it): no auto pull while mounted
        if (a.AutoEngage && Auto && clientReady && present && dutyRestartAt < 0 && tick >= nextEngageTick &&
            (!inCombat || NoLivingTarget()) && !runs.IsMounted(Owner,CharacterId))
        {
            nextEngageTick = tick + (inCombat ? CombatWorld.TicksPerSecond / 2 : 2 * CombatWorld.TicksPerSecond);
            try
            {
                // An empty command selects the nearest monster in FieldWorlds.
                // A null choice in quest mode must skip the command entirely.
                var actor = Career();
                if (EngageChoice() is { } choice)
                {
                    fields.Command(actor, Op("engage"), "territory-engage", JsonSerializer.SerializeToElement(choice), tick, out var r);
                    Console.WriteLine($"ENGAGE tick {tick}: {JsonSerializer.Serialize(r, json)}");
                }
            }
            catch (RuleException e) { if (tick % 600 < 120 || tick - combatEndedAt < 8 * CombatWorld.TicksPerSecond || inCombat) Console.WriteLine($"ENGAGE tick {tick}: {e.Code}{(inCombat ? " (in combat, no living target)" : "")}"); }
        }
        FireTestAids();
        if (testDrops.Count > 0 && fields.Present(CharacterId))
        {
            foreach (var id in testDrops) fields.WorldOf(CharacterId).DropIntent(CharacterId, id, "client:no-request-testaid");
            testDrops.Clear();
        }
        // In quest mode wait for credit before selecting another target.
        // ChainPull is the sole caller of PrePull.
        if (!QuestPullsOnly) ChainPull();
        RoamStep();
    }

    /// <summary>E7 implementation_choice (owner direction: fight monsters of the character's level so the player's own casts land):
    /// auto-engage takes the nearest living monster within 24 m (inside the client spell range) of level L-3 or higher, on the same ground (6 m height); only when
    /// there is none does the rules' own nearest-monster choice apply. No number is changed.</summary>
    public const double EngagePickRadius = 24;
    private object? EngageChoice()
    {
        if (fields.View(Career(), tick) is not { } v) return QuestPullsOnly ? null : new { };
        if (playerChoice is not null)
        {
            if (v.Monsters.FirstOrDefault(m => m.Id == playerChoice && m.Health > 0 && m.State != "dead") is { } chosen &&
                Math.Sqrt((chosen.X - v.Self.X) * (chosen.X - v.Self.X) + (chosen.Z - v.Self.Z) * (chosen.Z - v.Self.Z)) <= EngagePickRadius)
                return new { targetId = chosen.Id };
            playerChoice = null;       // dead, gone or out of range: back to the automatic choice
        }
        var c = Career(); var lv = TrackProgress(c)?.Level ?? 1;
        // E13: a monster just dropped as unreachable (roamSkip) is not picked again by auto-engage either
        var wanted = QuestRoam.Wanted(quests, c.ClientQuests, QuestPullsOnly);
        var pick = v.Monsters.Where(m => (wanted is null || wanted.Contains(m.BNpcNameId)) && m.Health > 0 && m.Level >= lv - 3 && m.State != "dead" && m.State != "returning" && Math.Abs(m.Y - v.Self.Y) <= FieldWorlds.EngageVerticalLimit
                && !(roamSkip.TryGetValue(m.Id, out var until) && until > tick))
            .Select(m => (m, d: Math.Sqrt((m.X - v.Self.X) * (m.X - v.Self.X) + (m.Z - v.Self.Z) * (m.Z - v.Self.Z))))
            // e7b: a 30 m pick (the rules' TargetRadius) left the monster beyond the client's spell range (「目標在射程之外。」,
            // LogMessage 566: client range = Action range 25 m + both hitboxes, MEASURED 0x894b67); the standing player never closes in
            .Where(x => x.d <= EngagePickRadius).OrderBy(x => x.d).Select(x => x.m)
            // e7b: the client refused casts with 「看不到目標。」 (LogMessage 562, MEASURED sender path 0x894aa0); prefer a monster the
            // rules' collision also sees at eye height (the client's own collision can still differ when the monster moves)
            .FirstOrDefault(m => fields.Territories.TryGetValue(territory, out var ft) && ft.Map.Collision.World.HasLineOfSight(
                new Vector3((float)v.Self.X, (float)v.Self.Y + 1.6f, (float)v.Self.Z), new Vector3((float)m.X, (float)m.Y + 1.4f, (float)m.Z)));
        if (pick is null && wanted is not null) return null;
        return pick is null ? new { } : new { targetId = pick.Id };
    }

    private bool wasInCombat; private long combatEndedAt = long.MinValue / 2;
    private bool NoLivingTarget()
    {
        var w = fields.WorldOf(CharacterId);
        if (w.IsCasting(CharacterId)) return false;
        if (w.PendingIntent(CharacterId) is not null) return false;
        var t = w.TargetOf(CharacterId);
        return t is null || !w.TryGetEnemy(t,out _,out var health,out _) || health <= 0;
    }

    private string? EngagePickId() => JsonSerializer.SerializeToElement(EngageChoice()) is { ValueKind: JsonValueKind.Object } e &&
        e.TryGetProperty("targetId", out var id) ? id.GetString() : null;

    private void TownExit(TerritoryExit exit)
    {
        townArmed = false;
        if (fields.CanEnter(exit.DestinationTerritoryId, exit.DestinationPopId))
        {
            var traveler = Career();
            if (!fields.CanVisitWithJob(traveler, exit.DestinationTerritoryId))
            {
                Say("artisans: equip a combat weapon before leaving town");
                return;
            }
            fields.EnterFromTown(traveler, exit.DestinationTerritoryId, exit.DestinationPopId!.Value, tick);
            territory = exit.DestinationTerritoryId;
            wantAllies = false; ApplyCompanions();
            ZoneChanged();
        }
        // E26 live 2026-12-12 (owner walked 130 -> 131 and the client stayed black): a town exit whose destination is another town
        // is not a field entry; hand it to the travel lane's zone-line table, the same path an unknown exit already takes.
        else if (!TravelZoneJump(exit.InstanceId)) Say($"exit {exit.InstanceId} -> {exit.DestinationTerritoryId}: destination not served");
    }

    // ------------------------------------------------------------------------------------------------ travel lane (E14 merge)
    private static Vector3? ExactLanding(TerritoryMap map, double x, double y, double z)
    {
        var mover = map.Collision.Mover;
        if (!mover.World.TryGetGround((float)x,(float)z,(float)y+1,(float)y-1,
                mover.Settings.MinStandNormalY,out var floor,out _) || !(Math.Abs(floor-y) < 1)) return null;
        var feet = new Vector3((float)x,floor,(float)z);
        return mover.CanStandAt(feet) ? feet : null;
    }

    private static readonly HashSet<string> MovingTravelOps = new(StringComparer.Ordinal) { "zone-line", "teleport-commit", "aethernet", "return", "city-flight" };

    /// <summary>After an accepted travel-result that moved the character (zone line, teleport commit, aethernet, return commit): arrive there.</summary>
    private void ArriveIfMoved(object answer, string why, bool returnCommit = true, TownLocation? before = null)
    {
        var e = JsonSerializer.SerializeToElement(answer, json);
        if (!e.TryGetProperty("accepted", out var acc) || acc.ValueKind != JsonValueKind.True) return;
        var op = e.GetProperty("op").GetString() ?? "";
        if (!MovingTravelOps.Contains(op) || op == "return" && !returnCommit) return;
        var feeTaken = e.TryGetProperty("fee", out var fee) && fee.ValueKind == JsonValueKind.Number ? fee.GetInt64() : 0;
        void GilSlot(long g) => Emit(new { type = "inv-loot", source = "gil", bnpcName = 0, accepted = true, reason = (string?)null, drops = Array.Empty<object>(),
            changed = new[] { new { c = 2000, s = 0, item = 1, qty = g, hq = false, cond = 0, primary = false } }, itemLevel = (int?)null, gil = g });
        // E14 (e14-t4, confirmed in frame): the rules took the fee (3000 -> 2780 -> 2562 -> 2383) but the client kept showing 3,000 gil.
        // Send the gil slot like any other server-side gain (835 for container 2000, item 1; no chat line for source "gil"). Kept before the
        // arrival (the measured order); E16: a refused arrival sends the refunded value right after.
        if (feeTaken > 0 && e.TryGetProperty("gil", out var gil) && gil.ValueKind == JsonValueKind.Number) GilSlot(gil.GetInt64());
        if (ArriveTravel(e.GetProperty("territory").GetInt32(), e.GetProperty("x").GetDouble(), e.GetProperty("y").GetDouble(), e.GetProperty("z").GetDouble(),
            e.GetProperty("rot").GetDouble(), why)) return;
        // E15 never-stuck (e15-a2): the move was accepted but the arrival refused; E16: undo the fee and the stored location first
        long refunded = 0;
        try
        {
            var r = runs.TravelRefund(Op("travel-refund"), feeTaken, before, op + " " + why);
            if (r.Accepted) { refunded = feeTaken; if (feeTaken > 0) GilSlot(r.GilAfter); }
            Console.WriteLine($"TRAVEL refund after refused arrival ({op}): fee {feeTaken} accepted={r.Accepted} reason={r.Reason} gil {r.GilAfter} location {before?.TerritoryId}");
        }
        catch (Exception ex) when (ex is RuleException or InvalidOperationException) { Say($"travel: refund failed: {ex.Message}"); }
        Emit(new { type = "travel-failed", op, reason = "arrival-refused", territory = e.GetProperty("territory").GetInt32(), refunded });
    }

    /// <summary>
    /// Move the character to another territory (or another point of this one) for a travel result or the labelled `travel to` test aid:
    /// a served field -> FieldWorlds.ArriveByClient (leaves the old session, new monsters from the dataset); a town -> the saved town location and
    /// the town presence. Then the normal `zone` message (front: actors deleted, PrepareZoning + InitZone, PlayerSpawn after the client's 866).
    /// Allies leave on a territory change (recruited only while content needs a party, as on a walked exit).
    /// </summary>
    private bool ArriveTravel(int dest, double x, double y, double z, double rot, string why)
        => ArriveTravelCore(dest,x,y,z,rot,why,false);

    private bool ArriveWard(int dest, double x, double y, double z, double rot, string why)
        => ArriveTravelCore(dest,x,y,z,rot,why,true);

    private bool ArriveTravelCore(int dest, double x, double y, double z, double rot, string why, bool ward)
    {
        if (dest==339 && (!ward || housingHost is null ||
            !territories.Maps.TryGetValue(339,out var mist) || mist.Kind!="mist-ferry")) return false;
        if (!fields.CanVisitWithJob(Career(), dest)) return false;
        var feet = new Vector3((float)x, (float)y, (float)z);
        try
        {
            if (dest != territory) { LeaveParty("zone change (" + why + ")"); runs.ClearBuyback(CharacterId); }   // E20: buy-back ends with the area
            if (fields.IsField(dest))
            {
                fields.ArriveByClient(Career(), dest, feet, rot, tick);
                territory = dest;
                ApplyCompanions();
            }
            else if (territories.Maps.ContainsKey(dest))
            {
                fields.ArriveByClient(Career(), dest, feet, rot, tick);     // leaves a field session (its run ends) and saves the town location
                runs.SaveTownLocation(Owner, CharacterId, new TownLocation(dest, Math.Round(x, 3), Math.Round(y, 3), Math.Round(z, 3), Math.Round(rot, 4)));
                EnterTerritory(dest);
            }
            else { Say($"travel {why}: territory {dest} is not served by this host"); return false; }
        }
        catch (Exception ex) when (ex is RuleException or ArgumentException or InvalidOperationException or KeyNotFoundException)
        {
            var reason=ex is RuleException r ? r.Code : ex.GetType().Name;
            Console.WriteLine($"TRAVEL refused ({why}): territory {dest} tick {tick} reason {reason}");
            Say($"travel {why}: arrival at {dest} refused: {reason} {ex.Message}");
            return false;
        }
        Console.WriteLine($"TRAVEL arrive ({why}): territory {dest} at ({x:F2},{y:F2},{z:F2}) rot {rot:F3} tick {tick} present={fields.Present(CharacterId)}");
        ZoneChanged();
        return true;
    }

    /// <summary>E26-ranges part B: what RoomWarpHost.Resolve needs to know now (only called with OF_ROOM_WARP=1).</summary>
    private RoomWarpState RoomWarpNow()
    {
        var career = Career(); var present = fields.Present(CharacterId);
        var feet = present && fields.View(career, tick) is { } v ? new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z) : townFeet;
        return new RoomWarpState(territory, feet, present && fields.InCombat(CharacterId), InDuty, deathReturning, career.ClientTravel is { Mounted: > 0 }, !clientReady,
            (IReadOnlySet<int>?)career.ClientQuests?.Completed ?? new HashSet<int>());
    }

    /// <summary>E26-ranges part B: an inner door (same territory): the town position, its exit arming and the saved location move with the
    /// character, then the front's ActorSetPos (`warp`). Inside a field world the normal arrival path relocates instead.</summary>
    private void RoomWarpInside(RoomWarpRecord r)
    {
        double x = Math.Round(r.Dest.X, 3), y = Math.Round(r.Dest.Y, 3), z = Math.Round(r.Dest.Z, 3), rot = Math.Round(r.DestFacing, 4);
        if (fields.Present(CharacterId)) { ArriveTravel(r.DestTerritory, x, y, z, rot, "room warp " + r.WarpRow); return; }
        WarpInsideTown(x,y,z,rot,"room warp " + r.WarpRow);
    }

    private void WarpInsideTown(double x,double y,double z,double rot,string reason)
    {
        runs.SaveTownLocation(Owner, CharacterId, new TownLocation(territory, x, y, z, rot));
        townFeet = new((float)x, (float)y, (float)z); townFacing = rot;
        townArmed = !territories.Maps.TryGetValue(territory, out var room) || room.Exits.All(e => !e.Contains(townFeet + new Vector3(0, 0.9f, 0)));
        Emit(new { type = "warp", x, y, z, rot, reason });
    }

    /// <summary>E26-fix (only with OF_QUEST_TRIAL ids): the front's "trial move &lt;quest&gt;" after an accepted trial talk. The point comes from the trial
    /// file's afterStep row that matches the career's CURRENT sequence (never from the front); town position, exit arming and the saved
    /// location move with the character, so a relog returns to the same point; then the front's ActorSetPos (`warp`). Repeating the command
    /// while the quest is still at that sequence moves again (usable as a rescue from the control file). INFERRED mechanism, never run live.</summary>
    private void TrialMoveInside(string name)
    {
        if (!int.TryParse(name[QuestTrial.LiftCommand.Length..].Trim(), out var qid) || !QuestTrialIds.Contains(qid))
        { Console.WriteLine($"QUEST TRIAL move ignored: '{name}' names no trial quest of this host"); return; }
        var seq = Career().ClientQuests?.Active.TryGetValue(qid, out var progress) == true ? progress.Seq : -1;
        if (QuestTrial.AfterStepMove(a.ProjectRoot, qid, seq) is not { } mv)
        { Console.WriteLine($"QUEST TRIAL move ignored: quest {qid} at seq {seq} has no afterStep move in its trial file"); return; }
        if (qid==66055)
        {
            if (seq==1 && territory==132 && !InDuty && !fields.Present(CharacterId) &&
                mv.Territory==331 && mv.PopRange==4313619 && territories.Maps.ContainsKey(331) &&
                dutyHost?.Catalog.Duties.ContainsKey(58)==true)
                ArriveTravel(331,mv.X,mv.Y,mv.Z,1.42254,"Garuda trial departure");
            return;
        }
        if (mv.Territory != territory || InDuty || fields.Present(CharacterId))
        { Console.WriteLine($"QUEST TRIAL move ignored: quest {qid} moves inside {mv.Territory}, the character is in {territory}{(InDuty ? " (duty)" : fields.Present(CharacterId) ? " (field world)" : "")}"); return; }
        double x = Math.Round(mv.X, 3), y = Math.Round(mv.Y, 3), z = Math.Round(mv.Z, 3), rot = Math.Round(townFacing, 4);
        townFeet = new((float)x, (float)y, (float)z);
        townArmed = !territories.Maps.TryGetValue(territory, out var here) || here.Exits.All(e => !e.Contains(townFeet + new Vector3(0, 0.9f, 0)));
        runs.SaveTownLocation(Owner, CharacterId, new TownLocation(territory, x, y, z, rot));
        Console.WriteLine($"QUEST TRIAL move: quest {qid} at seq {seq}: {CharacterId} -> ({x:F3},{y:F3},{z:F3}) in {territory}, PopRange {mv.PopRange}; location saved [INFERRED mechanism: ActorSetPos in place] (tick {tick})");
        Emit(new { type = "warp", x, y, z, rot, reason = $"trial move quest {qid} PopRange {mv.PopRange} (INFERRED mechanism)" });
    }

    /// <summary>E14 TEST AIDS (labelled `TRAVEL TESTAID`, control file only, never acceptance play): server-side travel without client input.
    ///   travel to &lt;territory&gt; [x y z rot]   arrive directly (no coordinates: a field's arrival PopRange, a town's first PopRange)
    ///   travel zone-line &lt;exitId&gt;            the rules op a client 527 would trigger (data/original-client/travel/zone-lines.json)
    ///   travel attune &lt;aetheryte...&gt;        events-lane attunement (front: ACS 509 per id)
    ///   travel unlock-mount &lt;mount&gt; | unlock-flight &lt;territory&gt; | sethome &lt;aetheryte&gt;
    /// Teleport / mount / dismount / seat are driven by the front (bridge_front `travel ...`), which sends the same travel-op a client packet would.</summary>
    /// <summary>E26-duty: the opening-territory test used by the duty registration guard and the `travel to` guard (same rule as the TravelHost
    /// delegate built in Load; false whenever OF_OPENING is off, because no map of kind "opening" is registered then).</summary>
    private bool IsOpeningTerritory(int t) => openingOn && territories.Maps.TryGetValue(t, out var om) && om.Kind == "opening";

    private void TravelTestAid(string name)
    {
        var w = name.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        Console.WriteLine($"TRAVEL TESTAID {name} tick {tick}");
        Say("TEST AID " + name);
        if (w.Length < 2) return;
        JsonObject Op1(string op, params (string k, JsonNode? v)[] args)
        {
            var o = new JsonObject { ["type"] = "travel-op", ["ctx"] = 0L, ["op"] = op };
            foreach (var (k, v) in args) o[k] = v;
            return o;
        }
        void Run(JsonObject req, bool commit = true)
        {
            if (travelHost is null) { Emit(TravelHost.NotAttached(req)); return; }
            var before = Career().TownLocation;
            if (travelHost.Handle(req) is { } ans) { Emit(ans); Console.WriteLine($"TRAVEL TESTAID result {JsonSerializer.Serialize(ans, json)}"); ArriveIfMoved(ans, "testaid " + (string?)req["op"], commit, before); }
        }
        switch (w[1])
        {
            case "to" when w.Length >= 3 && int.TryParse(w[2], out var dest):
                // E26-duty, behind OF_OPENING_NO_EXIT=1 (E26-fix): this aid never passes TravelHost, so the opening-territory refusal is repeated here; OF_OPENING_TESTAID_EXIT=1 (read per call) keeps it as the labelled rescue hatch
                if (OpeningNoExit && IsOpeningTerritory(territory) && Environment.GetEnvironmentVariable("OF_OPENING_TESTAID_EXIT") != "1") { Say($"travel to {dest} refused in the opening territory {territory}: {TravelHost.OpeningRefusal} (test aid; set OF_OPENING_TESTAID_EXIT=1 to use it as a rescue)"); break; }
                if (w.Length >= 6 && double.TryParse(w[3], System.Globalization.CultureInfo.InvariantCulture, out var tx) && double.TryParse(w[4], System.Globalization.CultureInfo.InvariantCulture, out var ty) &&
                    double.TryParse(w[5], System.Globalization.CultureInfo.InvariantCulture, out var tz))
                {
                    var tr = w.Length >= 7 && double.TryParse(w[6], System.Globalization.CultureInfo.InvariantCulture, out var r0) ? r0 : 0;
                    ArriveTravel(dest, tx, ty, tz, tr, "testaid to");
                }
                else if (fields.IsField(dest))
                {
                    if (dest != territory) LeaveParty("zone change (testaid to)");
                    try { if (fields.Present(CharacterId)) fields.Leave(CharacterId, "travel-testaid", tick); fields.EnterAtArrival(Career(), dest, tick, null); territory = dest; ApplyCompanions(); ZoneChanged(); }
                    catch (RuleException e) { Say($"travel to {dest} refused: {e.Code}"); }
                }
                else if (territories.Maps.TryGetValue(dest, out var town))
                {
                    var pop = town.Pops.Values.First();
                    ArriveTravel(dest, pop.Position.X, pop.Position.Y, pop.Position.Z, pop.Facing, "testaid to");
                }
                else Say($"travel to {dest}: not served");
                break;
            case "zone-line" when w.Length >= 3 && long.TryParse(w[2], out var exitId):
                Run(Op1("zone-line", ("exitId", exitId)));
                break;
            case "attune":
                var ids = w.Skip(2).Select(s => int.TryParse(s, out var v) ? v : 0).Where(v => v > 0).ToArray();
                foreach (var id in ids) runs.AetheryteAttune(Op("travel-attune-testaid"), id);
                Emit(new { type = "travel-attuned", ids });
                if (travelHost is not null) Emit(travelHost.Sync());
                break;
            case "unlock-mount" when w.Length >= 3 && int.TryParse(w[2], out var mount):
                Run(Op1("unlock-mount", ("mount", mount)));
                break;
            case "unlock-flight" when w.Length >= 3 && int.TryParse(w[2], out var ft):
                Run(Op1("unlock-flight", ("territory", ft)));
                break;
            case "sethome" when w.Length >= 3 && int.TryParse(w[2], out var home):
                Run(Op1("set-home", ("aetheryte", home)));
                break;
            default:
                Say("travel test aid: unknown form: " + name);
                break;
        }
    }

    // ------------------------------------------------------------------------------------------------ E27 quest battles (OF_QUEST_BATTLE=instance, code only)
    /// <summary>The instance host over data/original-client/quest-battles/instance-bindings.json and its ports into this host (world, duty, clock).</summary>
    private QuestBattleInstanceHost QuestBattleInstanceAttach(string project)
    {
        var dir = Path.Combine(project, "data/original-client/quest-battles");
        var all = QuestBattleInstanceHost.ParseTokens(StationSwitches.QbWire);
        var unknown = all.Where(t => !QuestBattleInstanceHost.Tokens.Contains(t)).ToList();
        var host = new QuestBattleInstanceHost(QuestBattleInstanceDef.Load(Path.Combine(dir, "instance-bindings.json")), quests!, runs, Op, Say,
            all.Where(t => QuestBattleInstanceHost.Tokens.Contains(t)).ToHashSet(StringComparer.Ordinal))
        {
            DutyOn = () => dutyHost is not null,
            Busy = () => dutyHost?.Active is not null || fields.InQuestBattle(CharacterId) || ArtisanCatalog.IsClass(Career().SelectedJobId),
            InOpening = () => IsOpeningTerritory(territory),
            Now = () => tick / (double)CombatWorld.TicksPerSecond,
            IfritDestination = quests?.Find(65879)?.IsTrial==true && territories.IfritReturn(3,339,275) is {} camp
                ? new QuestBattleSpot(146,camp.Pop.Position.X,camp.Pop.Position.Y,camp.Pop.Position.Z,camp.Pop.Facing) : null,
            ArchonDestination = archonDestination,
            TakeArchonReceipt = CollectArchonVictory,
            SourceTerritory = () => territory,
            ReadContestAttempt = () => contestAttempt,
            EnterWorld = QuestBattleWorldEnter,
            WavesOf = id => QuestBattleInstanceHost.FileWaves(dir, id),
            PlacementReady = (d,story) =>
                territories.QuestBattleHost(d.QuestId,d.QuestBattleId,d.TerritoryTypeId,d.HostTerritoryId) is {} map &&
                FieldWorlds.QuestBattleGrounded(map,story),
            TimeLimitOverrideS = double.TryParse(Environment.GetEnvironmentVariable("OF_QB_TIME_LIMIT_S"), System.Globalization.NumberStyles.Float,
                System.Globalization.CultureInfo.InvariantCulture, out var limit) && limit > 0 ? limit : 0
        };
        if (unknown.Count > 0) Console.WriteLine($"QB {QuestBattleInstanceHost.WireSwitch}: unknown tokens ignored: {string.Join(",", unknown)} (known: {string.Join(",", QuestBattleInstanceHost.Tokens)})");
        Console.WriteLine($"QB attached (OF_QUEST_BATTLE=instance): {host.Describe()}; needs OF_DUTY=1; code only, never run live");
        return host;
    }

    /// <summary>E27 quest-battle: leave the launch field (location saved there), set the battle territory's level sync and start the battle on the
    /// field world's quest-battle machinery. No 'zone' message: the front zones the client (quest-battle-enter -> the duty entry path).</summary>
    private (string? Refused, QuestBattleSpot Launch) QuestBattleWorldEnter(QuestBattleInstanceDef def, StoryQuestBattle story, bool companions)
    {
        var none = new QuestBattleSpot(territory, 0, 0, 0, 0);
        if (def.QuestBattleId==5061 && (companions || territory!=1053 || territories.FinaleReturn(7,867,1052)==null))
            return ("quest-battle-finale-unavailable",none);
        bool archon = def.QuestId==70057;
        if (archon && (def.QuestBattleId!=5060 || archonDestination==null || companions || territory!=140 ||
            !fields.CanInteract(CharacterId) || fields.TerritoryOf(CharacterId)!=140 || !runs.ArchonEntryReady(Op("archon-ready"))))
            return ("quest-battle-archon-unavailable",none);
        bool contest = def.QuestId == QuestContest.Quest;
        if (contest && (def is not { QuestBattleId: QuestContest.Battle, HostTerritoryId: QuestContest.From,
                TerritoryTypeId: QuestContest.Arena } || companions || territory != QuestContest.From ||
                !fields.Present(CharacterId) || !runs.QuestContestReady || contestAttempt?.Active == true))
            return ("quest-contest-unavailable", none);
        bool cityBattle=def is {QuestId:66196,QuestBattleId:44,TerritoryTypeId:274,HostTerritoryId:130};
        if (cityBattle && (territory!=130 || companions || fields.Present(CharacterId) || quests?.Find(66196)?.IsTrial!=true))
            return ("quest-battle-city-unavailable",none);
        if (territories.QuestBattleHost(def.QuestId,def.QuestBattleId,def.TerritoryTypeId,def.HostTerritoryId) is not {} host)
            return ("quest-battle-not-served", none);
        if (fields.InQuestBattle(CharacterId)) return ("quest-battle-busy", none);
        // E28 (E27 review S3): refuse BEFORE the field is left, so a refusal never leaves the character outside every world; the launch point is
        // the one Leave saves (the current position), falling back to the saved location read before it
        // Town movement updates townFeet, not the persisted arrival point. Save the conversation position for return.
        if (cityBattle) runs.SaveTownLocation(Owner, CharacterId,new TownLocation(130,townFeet.X,townFeet.Y,townFeet.Z,townFacing));
        if (runs.GetCharacter(Owner, CharacterId).Career.TownLocation is not { } before) return ("quest-battle-no-launch", none);
        if (fields.Present(CharacterId)) fields.Leave(CharacterId, "quest-battle", tick);
        var career = runs.GetCharacter(Owner, CharacterId).Career;
        var launch = career.TownLocation ?? before;
        try
        {
            if (!companions) LeaveParty("quest battle entered (solo, CFC ContentMemberType 1)");
            fields.LevelSync[def.TerritoryTypeId] = def.LevelSync;
            if (contest)
            {
                contestVictory = null;
                contestAttempt = runs.BeginQuestContest(Op("contest-start"), territory, QuestContest.Keeper, QuestContest.Marker)
                    ?? throw new RuleException("contest-entry-refused", "Quest contest is not available.");
                fields.StartQuestContest(career, story, host, launch, tick, contestAttempt);
            }
            else if (archon) fields.StartArchon(career,story,host,launch,tick,() => qbInstance!.Due()!=null);
            else fields.StartQuestBattleInstance(career, story, host, launch, tick, companions);
        }
        catch (Exception error) when (error is RuleException or ArgumentException or InvalidOperationException or KeyNotFoundException)
        {
            if (contest || archon)
            {
                if (contest) DiscardQuestContest();
                fields.LevelSync.Remove(def.TerritoryTypeId);
                if (fields.Present(CharacterId) && fields.TerritoryOf(CharacterId) == def.TerritoryTypeId)
                    fields.Leave(CharacterId, archon ? "archon-refused" : "contest-refused", tick, launch);
            }
            Console.WriteLine($"QB WORLD refused {error.Message}; back at the launch point");
            ArriveTravel(launch.TerritoryId, launch.X, launch.Y, launch.Z, launch.Facing, "quest battle refused");
            return ("quest-battle-start-failed", none);
        }
        territory = def.TerritoryTypeId;
        activities.ResetSession();
        shown.Clear(); shownStatus.Clear(); lastParty = []; shownGauge = NoGauge; clientReady = false;
        eventCursor = fields.WorldOf(CharacterId).LastEventSequence;
        Command("territory-auto", new { enabled = Auto });
        Console.WriteLine($"QB WORLD entered {def.TerritoryTypeId} QB{def.QuestBattleId} (host field {def.HostTerritoryId}, sync {def.LevelSync}) enemies {story.Enemies.Count} " +
            $"waves {story.Waves.Count} companions {companions} launch {launch.TerritoryId} ({launch.X:F2},{launch.Y:F2},{launch.Z:F2}) (tick {tick})");
        return (null, new QuestBattleSpot(launch.TerritoryId, launch.X, launch.Y, launch.Z, launch.Facing));
    }

    /// <summary>Per tick: the world's result (KO, win, stalemate) or the host's time limit ends the battle (quest-battle-state + a won quest's
    /// answers); after the world's result delay the character returns to the launch point (duty-result return, then the travel arrival).</summary>
    private void QuestBattleInstanceTick()
    {
        if (qbInstance!.Current is not { } cur) return;
        if (cur.Phase == "running")
        {
            var outcome = fields.QuestBattleOutcome(CharacterId);
            if (outcome is null && qbInstance.Due() is { } due && fields.EndQuestBattle(CharacterId, due, tick)) outcome = due;
            if (outcome is null && !fields.InQuestBattle(CharacterId)) outcome = "abandoned";      // the session is gone (left by another path)
            // The 5060 receipt is collected at the end of the field's return delay.
            if (outcome is not null && !(cur.Def.QuestBattleId==5060 && outcome=="won")) QuestBattleEnded(outcome);
            else if (cur.Def.QuestBattleId==60 && !cur.PickupSent && fields.InquestReady(CharacterId))
            {
                var p=InquestPickup.Position;
                Emit(new {type="quest-battle-state",phase="pickup",questBattleId=60,battle=cur.Nonce,
                    eobj=InquestPickup.BaseId,layout=InquestPickup.Layout,position=new[]{p.X,p.Y,p.Z}});
                cur.PickupSent=true;
            }
        }
        foreach (var done in fields.TakeFinishedQuestBattles(tick))
            if (done.CharacterId == CharacterId)
            {
                if (cur is {Phase:"running",Def.QuestId:70057,Def.QuestBattleId:5060} && done.Outcome=="won")
                    QuestBattleEnded(done.Outcome);
                QuestBattleReturn(done.Launch,cur.Def.QuestBattleId==5060 ? cur.Phase : done.Outcome);
                return;
            }
        if (qbInstance.Current is { Phase: not "running" } && !fields.InQuestBattle(CharacterId))
        {
            var l = qbInstance.Current.Launch;
            QuestBattleReturn(new TownLocation(l.Territory, l.X, l.Y, l.Z, l.Rot), qbInstance.Current.Phase);
        }
    }

    private void DiscardQuestContest()
    {
        contestAttempt?.Cancel();
        contestAttempt = null;
        contestVictory = null;
    }

    private void QuestBattleEnded(string outcome)
    {
        if (qbInstance!.Current is { Phase: "running", Def.QuestId: QuestContest.Quest } && outcome == "won")
            contestVictory = fields.TakeQuestContestVictory(CharacterId);
        if (qbInstance.Result(outcome, contestVictory) is not { } r) return;
        Emit(r.State);
        foreach (var o in r.Quest) Emit(QuestHost.ResultMessage(0, o));
        Console.WriteLine($"QB result {JsonSerializer.Serialize(r.State, json)} quest answers {r.Quest.Count} (tick {tick})");
    }

    private void QuestBattleReturn(TownLocation launch, string outcome)
    {
        var battle=qbInstance!.Current;
        if (battle is {Phase:"won",Def.QuestId:65879,Def.QuestBattleId:45} && qbInstance.IfritDestination is {} camp)
            launch=new TownLocation(camp.Territory,camp.X,camp.Y,camp.Z,camp.Rot);
        if (battle is {Phase:"won",Def.QuestId:70057,Def.QuestBattleId:5060} && qbInstance.ArchonDestination is {} archon)
            launch=new TownLocation(archon.Territory,archon.X,archon.Y,archon.Z,archon.Rot);
        if (qbInstance.Return() is not { } end) return;
        Emit(end);
        Console.WriteLine($"QB return {JsonSerializer.Serialize(end, json)}");
        if (fields.Present(CharacterId)) fields.Leave(CharacterId, "quest-battle-" + outcome, tick, launch);
        if (battle!=null) fields.LevelSync.Remove(battle.Def.TerritoryTypeId);
        if (battle is { Def.QuestId: QuestContest.Quest })
        {
            try
            {
                // Arrival creates a new field run. No advance on KO, timeout, stale ticket, or failed return.
                if (ArriveTravel(launch.TerritoryId, launch.X, launch.Y, launch.Z, launch.Facing, "contest return")
                    && outcome == "won" && battle.Phase == "won" && territory == QuestContest.From
                    && fields.Present(CharacterId) && fields.TerritoryOf(CharacterId) == QuestContest.From
                    && contestVictory is { Attempt.Active: true } won && ReferenceEquals(won.Attempt, battle.Attempt))
                {
                    var answer = runs.ReturnQuestContest(Op("contest-return"), won, territory);
                    Emit(QuestHost.ResultMessage(0, answer));
                }
            }
            finally { DiscardQuestContest(); }
            return;
        }
        if (outcome=="won" && launch.TerritoryId==1053 && battle is {Phase:"won",Def.QuestBattleId:5061,Def.QuestId:70058} &&
            quests?.Find(70058)?.IsTrial==true && Career().ClientQuests?.Active.TryGetValue(70058,out var final)==true &&
            territories.FinaleReturn(final.Seq,battle.Def.Cfc,battle.Def.TerritoryTypeId) is {} sands)
        {
            var pos=sands.Pop.Position;
            if (ArriveTravel(sands.Territory,pos.X,pos.Y,pos.Z,sands.Pop.Facing,"finale victory")) return;
        }
        if (outcome=="won" && battle is {Phase:"won",Def.QuestBattleId:65,Def.QuestId:66057} &&
            quests?.Find(66057)?.IsTrial==true && Career().ClientQuests?.Active.TryGetValue(66057,out var step)==true &&
            territories.EscapeDestination(step.Seq,launch.TerritoryId,default,true) is {} destination)
        {
            var pos=destination.Pop.Position;
            if (ArriveTravel(destination.Territory,pos.X,pos.Y,pos.Z,destination.Pop.Facing,"escape victory")) return;
        }
        ArriveTravel(launch.TerritoryId, launch.X, launch.Y, launch.Z, launch.Facing, "quest battle return");
    }

    /// <summary>quest-battle-op {op leave, mode abandon} (the front relays the client's CT 808 p2 0x80000000): abandoned, no quest change.</summary>
    private void QuestBattleLeave(string op, string mode)
    {
        var ended = op == "leave" && qbInstance!.Current is { Phase: "running" } && fields.EndQuestBattle(CharacterId, "abandoned", tick);
        Console.WriteLine($"QB leave op {op} mode {mode}: {(ended ? "abandoned" : "no running battle")} (tick {tick})");
    }

    /// <summary>TEST AID (labelled, never acceptance play): qb win | lose | leave | timeout | state.</summary>
    private void QuestBattleTestAid(string cmd)
    {
        var w = cmd.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        var sub = w.Length > 1 ? w[1] : "state";
        var outcome = sub switch { "win" => "won", "lose" => "lost", "leave" => "abandoned", "timeout" => "timeout", _ => null };
        if (outcome is not null)
        {
            var ended = qbInstance!.Current is { Phase: "running" } active &&
                (active.Def.QuestBattleId!=5060 || outcome!="won") && fields.EndQuestBattle(CharacterId, outcome, tick);
            Say($"qb {sub} (TEST AID): {(ended ? "battle ended " + outcome : "no running battle")}");
            return;
        }
        var c = qbInstance!.Current;
        Say(c is null ? "qb state: no quest battle" : $"qb state: QB{c.Def.QuestBattleId} quest {c.Def.QuestId} phase {c.Phase} enemies {c.Enemies} alive {fields.QuestBattleEnemiesAlive(CharacterId)}");
    }

    // ------------------------------------------------------------------------------------------------ duties (E16, OF_DUTY=1, code only)
    private (string JobId, string Role, int Level, IReadOnlyCollection<int> QuestsSeen, (int Territory, double X, double Y, double Z, double Rot) Here) DutyWho()
    {
        var c = Career();
        var role = "damage";
        try { role = catalog.Job(c.SelectedJobId).PartyRole; } catch (RuleException) { }
        var level = 1; var seen = new HashSet<int>();
        if (questHost is not null)
            try { var q = runs.GetQuestSnapshot(Op("duty-who")); level = q.Level; seen.UnionWith(DutyHost.UnlockQuests(q)); } catch (RuleException) { }
        var at = fields.Present(CharacterId) && fields.View(c, tick) is { } v
            ? (territory, v.Self.X, v.Self.Y, v.Self.Z, leviathanPlan!=null && territory==135 ? v.Self.Facing : 0.0)
            : (territory, c.TownLocation?.X ?? 0, c.TownLocation?.Y ?? 0, c.TownLocation?.Z ?? 0, c.TownLocation?.Facing ?? 0);
        return (c.SelectedJobId, role, level, seen, at);
    }

    /// <summary>Emit a duty-result and do the host side of it: "enter" ends the field party (recruited members belong to the duty now);
    /// "return" arrives at the launch location through the normal travel arrival (zone message). The instance territory itself is not served by
    /// this host (no field world for 1036 etc.): the front zones the client with duty_flow.zone_into_duty_steps (code only).</summary>
    private bool HasDutyLanding(DutyDef duty)
    {
        if (duty.Entrance is not [var x, var y, var z] || !fields.IsField(duty.Territory)) return false;
        var p = new Vector3((float)x, (float)y, (float)z);
        if (!float.IsFinite(p.X) || !float.IsFinite(p.Y) || !float.IsFinite(p.Z)) return false;
        var field = fields.Territories[duty.Territory];
        return field.Map.Kind == "instance" && FieldTerritory.Stand(field.Map.Collision, p) != null;
    }

    private void DutyAnswer(object answer)
    {
        var e = JsonSerializer.SerializeToElement(answer, json);
        if (!e.TryGetProperty("action", out var act)) { Emit(answer); return; }
        if (act.GetString() == "enter")
        {
            if (DutyCombat)
            {
                // A UI transition commits only when the character actually has an instance.
                var pending = dutyHost!.Active!;
                var ctx = e.GetProperty("ctx").GetInt64();
                if (!e.TryGetProperty("territory", out var dterr) || pending.Duty.Territory != dterr.GetInt32() ||
                    !DutyWorldEnter(e, dterr.GetInt32()))
                {
                    Emit(dutyHost.RefuseArrival(pending, ctx));
                    return;
                }
            }
            else LeaveParty("duty entered");
        }
        Emit(answer);
        Console.WriteLine($"DUTY {JsonSerializer.Serialize(answer, json)}");
        if (act.GetString() == "return")
        {
            ResetDutyTimers();
            if (fields.InInstance(CharacterId)) LeaveParty("duty over: recruited members leave");
        }
        // E22: duty clear EXP shown at once (same `level` message as kills and quests), for the client op and the test aid alike
        if (act.GetString() == "award")
            try { EmitLevelIfChanged(Career(), runs.GetCharacter(Owner, CharacterId), "duty"); } catch (RuleException) { }
        // E25 (B request R6): the clear advances every quest waiting on this duty (instance-entry steps); one quest-update per entry
        if (act.GetString() == "award" && e.TryGetProperty("op", out var aop) && aop.GetString() == "event" && questHost is not null && e.TryGetProperty("cfc", out var ccfc))
        {
            var qa = questHost.OnDutyAward(ccfc.GetInt32(),dutyHost?.Active);
            var qe = qa is null ? default : JsonSerializer.SerializeToElement(qa, json);
            var moved = qa is not null && qe.TryGetProperty("updated", out var up) ? up.EnumerateArray().ToList() : [];
            foreach (var entry in moved) Emit(new { type = "quest-update", entry });
            Console.WriteLine($"DUTY quests duty-cleared cfc {ccfc.GetInt32()}: {moved.Count} quest entries advanced");
        }
        if (act.GetString() == "return" && e.TryGetProperty("returnTerritory", out var rt))
        {
            if (ArriveTravel(rt.GetInt32(), e.GetProperty("x").GetDouble(), e.GetProperty("y").GetDouble(), e.GetProperty("z").GetDouble(), e.GetProperty("rot").GetDouble(), "duty return"))
                ObserveLeviathanReturn();
        }
    }

    /// <summary>E24 duty combat world (duty-instance-map-v1, implementation_choice): the launch field session ends with its location saved at the
    /// launch point; the character enters the duty's instance map at the duty-result entrance (the same point the front's instanced InitZone uses,
    /// INFERRED); the duty party's recruited jobs (DutyHost.FillParty) join as AI companions under the field companion rules. No 'zone' message:
    /// the front already zones the client into the instance (duty_enter_zone); the next Diff spawns the instance monsters and the party.</summary>
    private bool DutyWorldEnter(JsonElement e, int dutyTerritory)
    {
        var s = dutyHost!.Active!;
        if (!HasDutyLanding(s.Duty) || !fields.CanVisitWithJob(Career(), dutyTerritory)) return false;
        if (s.Duty.Cfc==72 && (!VerifyLeviathanField(s.Duty) || s.Launch.Territory!=135 ||
            dutyTerritory!=281 || territory!=135 || fields.TerritoryOf(CharacterId)!=135 ||
            fields.HumanDown(CharacterId) || !runs.LeviathanRegistered(Op("leviathan-entry"),s))) return false;
        if (s.Duty.Cfc==66 && (!VerifyMoogleField(s.Duty) || s.Launch.Territory!=152 ||
            dutyTerritory!=1067 || territory!=152 || fields.TerritoryOf(CharacterId)!=152 ||
            fields.HumanDown(CharacterId) || !runs.MoogleRegistered(Op("moogle-entry"),s))) return false;
        var hadField = fields.Present(CharacterId);
        var hadAllies = wantAllies;
        var lastSync = fields.LevelSync.GetValueOrDefault(dutyTerritory);
        var heldBefore = fields.HeldPlacements.GetValueOrDefault(dutyTerritory);
        // This party is the server's DutyHost confirmation. Never accept a job list from a client command.
        var fullParty = s.Duty.TotalPlayers == 8;
        var allyJobs = e.TryGetProperty("party", out var party)
            ? party.EnumerateArray().Where(p => !p.GetProperty("player").GetBoolean())
                .Select(p => p.GetProperty("jobId").GetString() ?? "").ToArray()
            : Array.Empty<string>();
        var launch = new TownLocation(s.Launch.Territory, s.Launch.X, s.Launch.Y, s.Launch.Z, s.Launch.Rot);
        var feet = new Vector3((float)e.GetProperty("x").GetDouble(), (float)e.GetProperty("y").GetDouble(), (float)e.GetProperty("z").GetDouble());
        var rot = e.TryGetProperty("rot", out var r) ? r.GetDouble() : 0;
        try
        {
            LeaveParty("duty entered");
            if (hadField) fields.Leave(CharacterId, "duty", tick, launch);
            if (s.Duty.LevelSync > 0) fields.LevelSync[dutyTerritory] = s.Duty.LevelSync;   // E24 level sync (rules kit, gear rule, HP at the sync)
            // E25 duty director (original-front-duty-director-sastasha-v1): placements the director spawns later stay out at entry
            fields.HeldPlacements.Remove(dutyTerritory); dutyMobSeen.Clear();
            ripplePhase = pendingRipples = 0;
            if (s.Duty.Cfc==11) fields.HeldPlacements[dutyTerritory]=DutyCatalog.VigilHeld();
            else if (s.Duty.Cfc==56 && s.Duty.Bosses is [{RequiredSpawn:(4126276,207)}])
                fields.HeldPlacements[dutyTerritory]=[..DutyCatalog.IfritHeld];
            else if (s.Duty.Cfc==57) fields.HeldPlacements[dutyTerritory]=DutyCatalog.TitanHeld();
            else if (s.Duty.Cfc==58) fields.HeldPlacements[dutyTerritory]=DutyCatalog.GarudaHeld();
            else if (s.Duty.Cfc==15) fields.HeldPlacements[dutyTerritory]=[DutyCatalog.CastrumAlternate];
            else if (s.Duty.Cfc==16) fields.HeldPlacements[dutyTerritory]=DutyCatalog.PraetoriumHeld();
            else if (s.Duty.Cfc==830) fields.HeldPlacements[dutyTerritory]=[4305719];
            else if (DirectorHeld(s.Duty.Cfc) is { Count: > 0 } held) { fields.HeldPlacements[dutyTerritory] = held; Console.WriteLine($"DUTY DIRECTOR held {held.Count} placements (cfc {s.Duty.Cfc})"); }
            if (!fields.ArriveByClient(Career(), dutyTerritory, feet, rot, tick, deferDutyParty:fullParty || s.Duty.Cfc is 6 or 8 or 11 or 15 or 16 or 57 or 58 or 830 ||
                s.Duty is {Cfc:56,Bosses:[{RequiredSpawn:(4126276,207)}]})) throw new RuleException("field-arrival-unavailable", "Instance arrival refused.");
            if (fullParty && !fields.TryRecruitDutyParty(CharacterId, s, allyJobs, tick))
                throw new RuleException("duty-party-unavailable", "Instance party refused.");
        }
        catch (Exception error) when (error is RuleException or ArgumentException or InvalidOperationException or KeyNotFoundException)
        {
            if (lastSync > 0) fields.LevelSync[dutyTerritory] = lastSync;
            else fields.LevelSync.Remove(dutyTerritory);
            if (heldBefore != null) fields.HeldPlacements[dutyTerritory] = heldBefore;
            else fields.HeldPlacements.Remove(dutyTerritory);
            Console.WriteLine($"DUTY WORLD refused {dutyTerritory} {error.GetType().Name}");
            // The front is still at the launch point. Restore a field without emitting a zone transition.
            wantAllies = hadAllies;
            try
            {
                if (fields.Present(CharacterId) && fields.TerritoryOf(CharacterId) == dutyTerritory)
                    fields.Leave(CharacterId, "duty-arrival-refused", tick, launch);
                if (hadField && !fields.Present(CharacterId))
                {
                    var back = new Vector3((float)launch.X, (float)launch.Y, (float)launch.Z);
                    fields.ArriveByClient(Career(), launch.TerritoryId, back, launch.Facing, tick);
                    eventCursor = fields.WorldOf(CharacterId).LastEventSequence;
                    shown.Clear(); shownStatus.Clear(); lastParty = [];
                }
                if (hadField && fields.Present(CharacterId)) ApplyCompanions();
            }
            catch (Exception recovery) when (recovery is RuleException or ArgumentException or InvalidOperationException or KeyNotFoundException)
            {
                Console.WriteLine($"DUTY WORLD launch restore refused {recovery.GetType().Name}");
            }
            return false;
        }
        territory = dutyTerritory;
        activities.ResetSession();
        questHost?.ArtisanHandIns?.Invalidate();
        shown.Clear(); shownStatus.Clear(); lastParty = []; shownGauge = NoGauge; clientReady = false;
        eventCursor = fields.WorldOf(CharacterId).LastEventSequence;
        ResetDutyTimers();
        var jobs = string.Join(",", allyJobs);
        wantAllies = true;
        if (!fullParty) Command("territory-companions", new { enabled = true, jobs });
        Command("territory-auto", new { enabled = Auto });
        var v = fields.View(Career(), tick);
        Console.WriteLine($"DUTY WORLD entered {dutyTerritory} cfc {s.Duty.Cfc} at ({v?.Self.X:F2},{v?.Self.Y:F2},{v?.Self.Z:F2}) party jobs [{jobs}] companions {fields.PartyAlive(CharacterId).Members - 1} monsters {fields.Territories[dutyTerritory].Spawns.Count} (tick {tick})");
        return true;
    }
    private void ResetDutyTimers()
    {
        dutyRestartAt = dutyPeaceSince = -1;
        dutyNextDone = false;
    }

    /// <summary>Self-test diagnostics: in the duty world, party size, living placements, distinct placement names.</summary>
    public (bool InWorld, int Members, int Living, IReadOnlyList<string> Names) DutyWorldSummary() =>
        (InDutyWorld, fields.PartyAlive(CharacterId).Members, fields.LivingMonsters(CharacterId).Count,
         fields.LivingMonsters(CharacterId).Select(m => m.Name).Distinct().ToList());
    public bool DutyInCombat => fields.Present(CharacterId) && fields.InCombatNow(CharacterId);
    public bool PartyDown => fields.Present(CharacterId) && fields.PartyAlive(CharacterId).Alive == 0;
    private long dutyPeaceSince = -1;

    /// <summary>TEST AID: move the party next to the next living placement (see DutyWorldTick). Returns false when nothing is left.</summary>
    private bool DutyNext(string mode)
    {
        if (!InDutyWorld || fields.View(Career(), tick) is not { } v) return false;
        var duty = dutyHost!.Active!.Duty;
        var bossIds = duty.Bosses.Select(b => b.BNpcNameId).ToList();
        var me = new Vector3((float)v.Self.X, (float)v.Self.Y, (float)v.Self.Z);
        var living = fields.LivingMonsters(CharacterId);
        var next = mode == "all" ? living.Where(m => !bossIds.Contains(m.BNpcNameId)).OrderBy(m => Vector3.DistanceSquared(m.Home, me)).FirstOrDefault() : default;
        if (next.Name is null)
            next = living.Where(m => bossIds.Contains(m.BNpcNameId) && !dutyHost.Active.BossesDown.Contains(m.BNpcNameId))
                .OrderBy(m => bossIds.IndexOf(m.BNpcNameId)).ThenBy(m => m.InstanceId).FirstOrDefault();
        if (next.Name is null) { if (!dutyNextDone) { dutyNextDone = true; Console.WriteLine($"DUTY TESTAID next: nothing left (tick {tick})"); } return false; }
        dutyNextDone = false;
        Console.WriteLine($"DUTY TESTAID next ({mode}): {next.Name} (BNpcName {next.BNpcNameId}, instance {next.InstanceId}) home {next.Home} (tick {tick})");
        MoveNearInstance(next.InstanceId);
        if (fields.View(Career(), tick) is { } nv)
        {
            fields.Relocate(CharacterId, new Vector3((float)nv.Self.X, (float)nv.Self.Y, (float)nv.Self.Z), nv.Self.Facing, tick);   // companions follow
            Emit(new { type = "warp", x = nv.Self.X, y = nv.Self.Y, z = nv.Self.Z, rot = nv.Self.Facing, reason = "duty next (TEST AID)" });
        }
        return true;
    }
    private bool dutyNextDone;
    private long dutyRestartAt = -1;

    /// <summary>E24: per tick inside the duty world: a party wipe -> duty-op wipe, then (OF_DUTY_WIPE_RESTART_S, default 6 s, the same delay the
    /// front's director restart uses) the party stands up at the entrance; a timed-out duty -> abandon (return).</summary>
    private void DutyWorldTick()
    {
        if (!InDutyWorld) return;
        DutyDirectorWatch();
        if (fields.TryTakeDutyWipe(CharacterId))
        {
            if (dutyHost!.OnFieldWipe(tick) is { } a) DutyAnswer(a);
            var delay = double.TryParse(Environment.GetEnvironmentVariable("OF_DUTY_WIPE_RESTART_S"), System.Globalization.CultureInfo.InvariantCulture, out var d) ? d : 6;
            dutyRestartAt = tick + (long)(delay * CombatWorld.TicksPerSecond);
            Console.WriteLine($"DUTY WORLD wipe (tick {tick}); restart at the entrance in {delay:F0} s");
        }
        if (dutyRestartAt >= 0 && tick >= dutyRestartAt)
        {
            dutyRestartAt = -1;
            DutyRestartAtEntrance("wipe restart");
        }
        // TEST AID (labelled, OF_DUTY_AUTOWALK=bosses|all, zero-input runs only): out of combat for 5 s -> the party is moved next to the
        // next living placement (bosses: the duty's bosses in catalogue order; all: the nearest living placement, bosses last). A teleport,
        // never the original's walk; doors/gimmicks (coral switches, keys) are not modelled (OPEN).
        if (Environment.GetEnvironmentVariable("OF_DUTY_AUTOWALK") is "bosses" or "all" && dutyRestartAt < 0 && !fields.HumanDown(CharacterId))
        {
            if (fields.InCombatNow(CharacterId)) dutyPeaceSince = -1;
            else if (dutyPeaceSince < 0) dutyPeaceSince = tick;
            else if (tick - dutyPeaceSince >= 5 * CombatWorld.TicksPerSecond) { dutyPeaceSince = -1; DutyNext(Environment.GetEnvironmentVariable("OF_DUTY_AUTOWALK")!); }
        }
        if (dutyHost!.Active is { } s && s.TimedOut(tick, CombatWorld.TicksPerSecond))
        {
            Console.WriteLine($"DUTY WORLD time limit {s.Duty.TimeLimitMin} min reached (tick {tick}): abandon");
            if (dutyHost.Handle(new JsonObject { ["type"] = "duty-op", ["ctx"] = 0L, ["op"] = "abandon", ["mode"] = "timeout" }, tick) is { } a) DutyAnswer(a);
        }
    }

    /// <summary>E25: layout ids the duty director spawns later (data/original-client/duties/director-&lt;cfc&gt;.json "held"); OF_DUTY_DIRECTOR=0 off.</summary>
    public HashSet<long>? DirectorHeldFor(int cfc) => DirectorHeld(cfc);
    private HashSet<long>? DirectorHeld(int cfc)
    {
        if (Environment.GetEnvironmentVariable("OF_DUTY_DIRECTOR") == "0") return null;
        var path = Path.Combine(a.ProjectRoot, "data", "original-client", "duties", $"director-{cfc}.json");
        if (!File.Exists(path)) return null;
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        if (!doc.RootElement.TryGetProperty("held", out var h)) return null;
        var held = h.EnumerateArray().Select(x => x.GetInt64()).ToHashSet();
        if (cfc == 4 && sastashaEncounters)
        {
            var guards = doc.RootElement.GetProperty("ripples").GetProperty("guards");
            var pairs = guards.EnumerateObject().ToDictionary(x => x.Name, x => x.Value.GetInt64());
            if (pairs.Count != 4 || pairs.GetValueOrDefault("2000405") != 3978761 ||
                pairs.GetValueOrDefault("2000406") != 3978770 || pairs.GetValueOrDefault("2000407") != 4064937 ||
                pairs.GetValueOrDefault("2000408") != 4064938 || held.Overlaps(pairs.Values))
                throw new InvalidDataException("CFC4 ripple placement mismatch");
            held.UnionWith(pairs.Values);
        }
        return held;
    }
    private readonly bool sastashaEncounters = Environment.GetEnvironmentVariable("OF_SASTASHA_PRESENCE") == "1";
    private int ripplePhase, pendingRipples;
    private readonly Dictionary<long, (bool Dead, bool Engaged, int Pct)> dutyMobSeen = [];

    /// <summary>E25: duty-mob events for the front's director: a held placement spawning, any placement engaging, crossing each 10 % HP
    /// step, or dying (with its position: Kawari drops the keys at the death position).</summary>
    private void DutyDirectorWatch()
    {
        if (!InDutyWorld || !fields.HeldPlacements.ContainsKey(territory)) return;
        var track = sastashaEncounters && territory == 1036 && dutyHost?.Active?.Duty.Cfc == 4;
        foreach (var m in fields.DirectorMobs(CharacterId))
        {
            if (m.Held)
            {
                if (track) dutyMobSeen.Remove(m.InstanceId);
                continue;
            }
            var pct = (int)Math.Ceiling(m.Percent / 10) * 10;
            var now = (m.Dead, m.Engaged, pct);
            if (!dutyMobSeen.TryGetValue(m.InstanceId, out var was))
            {
                dutyMobSeen[m.InstanceId] = now;
                // A reinforcement can join combat in the same tick it ceases to be held.
                if (!m.Dead && !(track && m.Engaged)) continue;
                was = (false, false, 100);
            }
            if (was == now) continue;
            dutyMobSeen[m.InstanceId] = now;
            bool watchedBoss = track && m.InstanceId is 4035056 or 3978771;
            if (track && m.InstanceId == 3978771)
            {
                if (!m.Engaged || m.Dead) ripplePhase = pendingRipples = 0;
                else
                {
                    var phase = pct switch { <= 40 => 3, <= 60 => 2, <= 80 => 1, _ => 0 };
                    if (phase > ripplePhase) ripplePhase = pendingRipples = phase;
                }
            }
            var ev = m.Dead && !was.Dead ? "dead" : m.Engaged && !was.Engaged ? "engaged" :
                watchedBoss && was.Engaged && !m.Engaged && !m.Dead ? "reset" :
                pct < was.Pct && !m.Dead ? "hp" : null;
            if (ev is null) continue;
            void Report(string kind)
            {
                Emit(new { type = "duty-mob", ev = kind, layout = m.InstanceId, pct = Math.Round(m.Percent, 1), x = m.Position.X, y = m.Position.Y, z = m.Position.Z });
                Console.WriteLine($"DUTY DIRECTOR mob {kind} layout {m.InstanceId} hp {m.Percent:F0}% (tick {tick})");
            }
            Report(ev);
            if (ev == "engaged" && watchedBoss && pct < 100) Report("hp");
        }
    }

    private void DutyDirectorOp(JsonObject m)
    {
        var op = (string?)m["op"] ?? "";
        if (!InDutyWorld) { Console.WriteLine($"DUTY DIRECTOR {op} ignored: not in the duty world"); return; }
        if (dutyHost?.Active?.Duty.Cfc is 66 or 72) return; // Only the field can change these encounters.
        switch (op)
        {
            case "guards":
                // One subset per currently active phase. A late callback cannot create an older wave.
                if (!sastashaEncounters || territory != 1036 || dutyHost?.Active?.Duty.Cfc != 4 ||
                    pendingRipples == 0 || (int?)m["stage"] != pendingRipples ||
                    m["layouts"] is not JsonArray rows || rows.Count == 0 || rows.Count > pendingRipples + 1) return;
                var guards = rows.Select(x => (long)x!).ToHashSet();
                if (guards.Count != rows.Count || guards.Any(x => x is not (3978761 or 3978770 or 4064937 or 4064938))) return;
                var count = fields.ReleaseSastashaGuards(CharacterId, guards, tick);
                Console.WriteLine($"DUTY DIRECTOR guards phase {pendingRipples} [{string.Join(",", guards)}] -> {count} joined (tick {tick})");
                pendingRipples = 0;
                break;
            case "release":
                if (dutyHost?.Active?.Duty is {Cfc:56,Bosses:[{RequiredSpawn:(4126276,207)}]}) return;
                if (dutyHost?.Active?.Duty.Cfc is 11 or 15 or 16 or 57 or 58 or 77 or 830) return;
                var ids = (m["layouts"] as JsonArray ?? []).Select(x => (long)x!).ToArray();
                var n = fields.ReleasePlacements(CharacterId, ids, tick);
                Console.WriteLine($"DUTY DIRECTOR release [{string.Join(",", ids)}] -> {n} spawned (tick {tick})");
                break;
            case "afflict":
                var ok = fields.Afflict(CharacterId, (int)m["status"]!, (string?)m["name"] ?? "", (double)m["seconds"]!, "duty-director");
                Console.WriteLine($"DUTY DIRECTOR afflict {CharacterId} status {(int)m["status"]!} {(double)m["seconds"]!} s -> {ok}");
                break;
            case "goto":     // TEST AID (labelled; front OF_DUTY_DIRECTOR_AUTO=1 only): the party is moved next to a placement or a point
                if (m["layout"] is { } lay) MoveNearInstance((long)lay!);
                else if (m["x"] is not null && fields.View(Career(), tick) is { }) fields.Relocate(CharacterId, new Vector3((float)m["x"]!, (float)m["y"]!, (float)m["z"]!), 0, tick);
                if (fields.View(Career(), tick) is { } nv)
                {
                    fields.Relocate(CharacterId, new Vector3((float)nv.Self.X, (float)nv.Self.Y, (float)nv.Self.Z), nv.Self.Facing, tick);
                    Emit(new { type = "warp", x = nv.Self.X, y = nv.Self.Y, z = nv.Self.Z, rot = nv.Self.Facing, reason = "duty director goto (TEST AID)" });
                }
                Console.WriteLine($"DUTY DIRECTOR TESTAID goto {(m["layout"] is { } l2 ? "layout " + l2 : "point")} (tick {tick})");
                break;
        }
    }

    private double[] DutyCheckpoint() =>
        dutyHost!.Active!.UltimaSecondPhase && fields.UltimaCheckpoint(CharacterId) is {} p
            ? [p.X,p.Y,p.Z] : dutyHost.Active.Duty.Entrance ?? [0,0,0];

    private void DutyRestartAtEntrance(string why)
    {
        var en = DutyCheckpoint();
        if (!fields.RestartDutyParty(CharacterId, new Vector3((float)en[0], (float)en[1], (float)en[2]), 0, tick)) return;
        ApplyWeakness(why);
        if (fields.View(Career(), tick) is { } v)
            Emit(new { type = "warp", x = v.Self.X, y = v.Self.Y, z = v.Self.Z, rot = v.Self.Facing, reason = "duty " + why });
        Console.WriteLine($"DUTY WORLD {why}: party revived at the entrance (tick {tick})");
    }

    /// <summary>E16 TEST AIDS (labelled, OF_DUTY=1 only, control file): duty list | duty start &lt;cfc&gt; (skips the unlock, registers and commences) |
    /// duty clear (every boss down) | duty coffer &lt;n&gt; | duty wipe | duty leave.</summary>
    private void DutyTestAid(string cmd)
    {
        var w = cmd.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        Console.WriteLine($"DUTY TESTAID {cmd} tick {tick}"); Say("TEST AID " + cmd);
        JsonObject O(string op) => new() { ["type"] = "duty-op", ["ctx"] = 0L, ["op"] = op };
        void H(JsonObject m, bool skip = false) { if (dutyHost!.Handle(m, tick, skip) is { } a) DutyAnswer(a); }
        switch (w.Length > 1 ? w[1] : "")
        {
            case "list": H(O("list")); break;
            case "start" when w.Length > 2 && int.TryParse(w[2], out var cfc):
            {
                if (cfc is (66 or 72) && dutyHost!.Active!=null) break;
                var r = O("register"); r["cfc"] = cfc; H(r, skip: true);
                var c = O("commence"); c["answer"] = "commence";
                if (cfc is (66 or 72))
                {
                    if (dutyHost!.Active is not {Duty.Cfc:66 or 72, Phase:DutyPhase.Registered} ticket) break;
                    c["cfc"] = cfc; c["instance"] = ticket.Instance;
                }
                H(c); break;
            }
            case "clear":
                if (dutyHost!.Active is { } s) foreach (var b in s.Duty.Bosses) { var e = O("event"); e["kind"] = "boss-down"; e["bnpcName"] = b.BNpcNameId; H(e); }
                break;
            case "coffer" when w.Length > 2 && int.TryParse(w[2], out var n): { var c = O("coffer"); c["index"] = n; H(c); break; }
            case "wipe": H(O("wipe")); break;
            case "next": DutyNext(w.Length > 2 ? w[2] : "all"); break;   // E24 TEST AID: move the party next to the next living placement
            case "world":
                Console.WriteLine($"DUTY WORLD state inDutyWorld={InDutyWorld} territory={territory} party={fields.PartyAlive(CharacterId)} living={fields.LivingMonsters(CharacterId).Count} bossesDown=[{string.Join(",", dutyHost!.Active?.BossesDown ?? [])}]");
                break;
            case "leave": { var l = O("leave"); l["mode"] = w.Length > 2 ? w[2] : "alone"; H(l); break; }
            default: Say("duty test aids: list | start <cfc> | clear | coffer <n> | wipe | leave"); break;
        }
    }

    private void LeaveParty(string why)
    {
        if (wantAllies) Say("allies leave: " + why);
        wantAllies = false; ApplyCompanions();
    }

    private void ZoneChanged()
    {
        dutyHost?.CancelPendingFieldTrial();
        activities.ResetSession();
        questHost?.ArtisanHandIns?.Invalidate();
        questHost?.Batch?.Reset();
        shown.Clear(); shownStatus.Clear(); lastParty = []; shownGauge = NoGauge; clientReady = false; RememberStart();
        eventCursor = fields.Present(CharacterId) ? fields.WorldOf(CharacterId).LastEventSequence : 0;
        EmitEntered("zone");
    }

    private void EmitEntered(string kind)
    {
        // A committed zone change and an explicit relog both emit an entry.
        if (territory==212 && questHost?.SylphLetterTrial==true) questHost.OnSylphArrival();
        snapSettleUntil = tick + (long)(SnapSettleSeconds * CombatWorld.TicksPerSecond);   // E11: entry ground snap
        var career = Career();
        double x, y, z, rot; int hp = 0, mp = 0;
        string? waterState=null;
        if (fields.Present(CharacterId) && fields.View(career, tick) is { } v)
        {
            x = v.Self.X; y = v.Self.Y; z = v.Self.Z; rot = v.Self.Facing; hp = v.Self.Health;
            // A scripted dive changes zones without a client dive request.
            if (kind=="zone" && territory is 613 or 813 or 957 && v.Self.Movement is "dive" or "swim" &&
                !InDuty && Environment.GetEnvironmentVariable("OF_DIVE")=="1")
                waterState=v.Self.Movement;
        }
        else { x = townFeet.X; y = townFeet.Y; z = townFeet.Z; rot = townFacing; }
        if (fields.Present(CharacterId) && fields.WorldOf(CharacterId).Snapshot().Actors.FirstOrDefault(p => p.Id == CharacterId) is { } me)
        { hp = me.Health; mp = me.Mana; }
        var lvl = TrackProgress(career)?.Level ?? 1;
        // E21 owner bug (HP 100 in town at Lv6): a town has no rules actor, so the host sends the same level max HP the field actor gets
        // (FieldWorlds.LevelHealth, data/original-client/level-health.json) at full HP, instead of the front's 100 placeholder.
        var hpMax = fields.LevelHealth is { } lh ? lh(career.SelectedJobId, lvl) : 0;
        // E21 stat pipeline: the same max HP the character window gets (level, class, tribe, gear, food)
        PlayerStatsResult? entryStats = null;
        try { entryStats = CurrentStats(tick); } catch (Exception error) { Say("player stats: " + error.Message); }
        if (entryStats is not null) hpMax = entryStats.MaxHp;        if (hp <= 0 && hpMax > 0 && !fields.Present(CharacterId)) hp = hpMax;
        if (mp <= 0 && !fields.Present(CharacterId)) mp = 10000;
        var entry = new { type = kind, territory, x, y, z, rot, characterId = CharacterId, name = career.DisplayName, jobId = career.SelectedJobId,
            level = lvl, hp, hpMax, mp, auto = Auto, allies = wantAllies,
            howtoSeen = HowtoSeenList(), startingJobId = career.OriginalClass };
        if (waterState!=null) Emit(TravelHost.WaterFrame(entry,CharacterId,"zone",waterState));
        else Emit(entry);
        if (entryStats is not null) { lastStatsKey = ""; ApplyPlayerStats(tick); }
    }

    /// <summary>Charamake (docs/original-client-charamake.md): attach the career of the lobby record the client logged in with,
    /// creating it at level 1 with the class's own starter weapon (Job.StarterEquipmentId, the TC ClassJob.ItemStartingWeapon
    /// item) when the record is new. A new character enters its class's start city at the given home-aetheryte position
    /// (front: ClassJob.StartingTown -> Town -> Aetheryte, data/original-client/charamake-tc.json); an existing one keeps its
    /// saved town location, else the host's --territory. The same rules host serves one character at a time.</summary>
    private string loadedId = "";

    /// <summary>E26-opening (OF_OPENING=1): the location a selected career enters at, decided before the normal rule reads it.
    ///  * A career created by this select (never an existing one) whose front named an opening territory that is registered here and belongs to
    ///    the career's own start city gets that territory and the data file's start point as its saved location (so a relog returns there).
    ///  * Login repair: a career saved in an opening territory that already holds (active or completed) the quest whose accept leaves the opening
    ///    is moved to the city at the same point (the accept-time move was interrupted or refused); it can never be stranded by that.
    /// Every other career is returned untouched.</summary>
    private CharacterView OpeningSelect(JsonObject m, bool created, CharacterView profile)
    {
        var at = profile.Career.TownLocation;
        if (created && at is null && m["openingTerritory"] is JsonValue ov && ov.TryGetValue<int>(out var ot))
        {
            var town = openingTowns.FirstOrDefault(t => t.OpeningTerritory == ot);
            if (town is null || !territories.OpeningCities.ContainsKey(ot) || town.City != profile.Career.OriginTownId)
            {
                Say($"select: opening territory {ot} is not served for this career (start city {profile.Career.OriginTownId}); using the normal start");
                return profile;
            }
            runs.SaveTownLocation(Owner, CharacterId, new TownLocation(ot, town.X, town.Y, town.Z, town.Facing));
            Console.WriteLine($"OPENING start: new career {CharacterId} ({town.City}) -> territory {ot} at ({town.X:F2},{town.Y:F2},{town.Z:F2}) facing {town.Facing:F3} [INFERRED: {town.Source}]");
            return runs.GetCharacter(Owner, CharacterId);
        }
        if (at is not null && territories.OpeningCities.TryGetValue(at.TerritoryId, out var city) && quests is not null && profile.Career.ClientQuests is { } log &&
            log.Active.Keys.Concat(log.Completed).FirstOrDefault(id => quests.Find(id) is { } q && OpeningRules.ExitCity(q, at.TerritoryId, territories.OpeningCities) == city) is int held && held != 0)
        {
            var to = openingExit?.Repair(CharacterId, held, city, territories, at) ?? at with { TerritoryId = city };     // E26-cutflags: PopRange point when the switch is on
            runs.SaveTownLocation(Owner, CharacterId, to);
            Console.WriteLine($"OPENING exit (login repair): {CharacterId} holds quest {held} but was saved in {at.TerritoryId} -> city {city} at ({to.X:F2},{to.Y:F2},{to.Z:F2})");
            return runs.GetCharacter(Owner, CharacterId);
        }
        return profile;
    }

    /// <summary>E26-opening (rule opening-exit-on-accept-v1, OpeningRules.ExitCity; implementation_choice): after an ACCEPTED quest-op accept in an
    /// opening territory of a quest whose issuer is there and whose receiver is in the city of the same bg pack, the character moves to that city
    /// through the normal travel arrival (saved location, town presence, `zone` message). Same coordinates: the two territories are one bg pack and
    /// the issuer / receiver Level rows of those quests are the same spot (INFERRED). A refused arrival leaves the quest accepted; the next login
    /// repairs it (OpeningSelect).</summary>
    private void OpeningExitOnAccept(JsonObject m, object answer)
    {
        var e = JsonSerializer.SerializeToElement(answer, json);
        if (!e.TryGetProperty("accepted", out var acc) || acc.ValueKind != JsonValueKind.True) return;
        if (m["questId"] is not JsonValue qv || !qv.TryGetValue<int>(out var questId) || quests?.Find(questId) is not { } q) return;
        if (fields.Present(CharacterId) || OpeningRules.ExitCity(q, territory, territories.OpeningCities) is not { } city) return;
        if (openingExit is not null)     // E26-cutflags (OF_OPENING_EXIT=1): PopRange arrival; waits for the front when the front asked for it
        { openingExit.Accepted(m, CharacterId, questId, q.Name, territory, city, territories, townFeet, townFacing, tick, ArriveTravel, Emit, Say); return; }
        Console.WriteLine($"OPENING exit: quest {questId} {q.Name} accepted in {territory} (issuer {q.IssuerNpc} @{q.IssuerTerritory}, receiver {q.ReceiverNpc} @{q.ReceiverTerritory}) " +
            $"-> city {city} at ({townFeet.X:F2},{townFeet.Y:F2},{townFeet.Z:F2}) tick {tick}");
        if (!ArriveTravel(city, townFeet.X, townFeet.Y, townFeet.Z, townFacing, "opening exit"))
            Say($"opening exit to {city} refused; quest {questId} stays accepted and the next login enters the city");
    }

    private void SelectCharacter(JsonObject m)
    {
        var id = (string?)m["careerId"] ?? throw new ArgumentException("select without careerId");
        if (!System.Text.RegularExpressions.Regex.IsMatch(id, @"\A[A-Za-z0-9_.:-]{1,64}\z")) throw new ArgumentException("bad careerId " + id);
        if (id != CharacterId)
        {
            questHost?.ResetMoogleEscort();
            if (fields.Present(CharacterId)) fields.Leave(CharacterId, "original-front-select", tick);
            if (wantAllies) { wantAllies = false; Say("allies leave: another character was selected"); }
            questHost?.HwJobs?.Reset(); questHost?.Batch?.Reset();
            CharacterId = id;
        }
        var created = false;
        if (!runs.ListCharacters(Owner).Any(c => c.CharacterId == id))
        {
            var job = (string?)m["job"] ?? throw new ArgumentException("select of a new character without job");
            runs.CreateCharacter(Op("create"), job, (string?)m["name"],
                InventoryHost.StarterAppearance(m, Environment.GetEnvironmentVariable("OF_STARTER_APPEARANCE") == "1"));
            if (catalog.Job(job).StarterEquipmentId is { } wid && encounters.Equipment.TryGetValue(wid, out var weapon))
            {
                runs.GrantEquipment(Op("starter-weapon"), wid);
                runs.Equip(Op("starter-weapon-equip"), weapon);
            }
            else Say($"select: no starter weapon for {job} (StarterEquipmentId {catalog.Job(job).StarterEquipmentId ?? "none"})");
            created = true;
            Console.WriteLine($"CHARAMAKE created career {id} {job} '{Career().DisplayName}' weapon {Career().Equipment.GetValueOrDefault("weapon") ?? "none"} (front weapon item {m["weaponItem"]})");
        }
        PreGrant(id);
        var profile = runs.GetCharacter(Owner, CharacterId);
        if (profile.Run is { } run && run.Mode != RunMode.Field) throw new InvalidOperationException("character is in a non-field run: " + run.Id);
        if (openingOn) profile = OpeningSelect(m, created, profile);     // E26-opening: may save a location (new career; login repair), nothing else
        // implementation_choice: a saved location wins; the character this host loaded at start (Load) keeps --territory as
        // before; any other career without a saved location (new, or never moved yet) enters its class start city.
        var saved = profile.Career.TownLocation?.TerritoryId;
        var atStart = saved is null && id != loadedId;
        int target = saved ?? (atStart ? ((int?)m["startTerritory"] ?? a.Territory) : a.Territory);
        // E13 TEST AID (labelled): OF_TEST_TERRITORY=<id> enters a selected character in that territory (zone change is not wired yet)
        if (int.TryParse(Environment.GetEnvironmentVariable("OF_TEST_TERRITORY"), out var testTerritory))
        {
            Say($"TEST AID OF_TEST_TERRITORY: {target} -> {testTerritory}");
            target = testTerritory; atStart = false;
        }
        // E26-opening rollback (implementation_choice): a career whose saved location is in an opening territory can only exist after a session
        // with OF_OPENING=1. With the switch off that territory is not served; instead of the host's --territory the character enters the
        // city of the same bg pack at the same point (same geometry) FOR THIS SESSION ONLY. The saved location is NOT rewritten: the first
        // quest's receiver and the issuer of the next main quest stand only in the opening territory, so a saved city location would strand
        // the career for good; with the save untouched the next OF_OPENING=1 login re-enters the opening territory. A real move made in
        // this session (zone line, teleport, Return) saves its destination as always. No other career reaches this branch.
        TownLocation? sessionOnly = null;
        if (!openingOn && saved == target && !fields.IsField(target) && !territories.Maps.ContainsKey(target) && profile.Career.TownLocation is { } openingAt &&
            OpeningData.Load(a.ProjectRoot).FirstOrDefault(t => t.OpeningTerritory == target) is { } back && territories.Maps.ContainsKey(back.CityTerritory))
        {
            Say($"select: the saved location is in the opening territory {target}, which is not served (OF_OPENING is off); entering the city {back.CityTerritory} at the same point for this session (the saved location stays {target})");
            Console.WriteLine($"OPENING rollback (session only, save kept in {target}): {CharacterId} -> city {back.CityTerritory} at ({openingAt.X:F2},{openingAt.Y:F2},{openingAt.Z:F2})");
            target = back.CityTerritory; sessionOnly = openingAt;
        }
        if (!fields.IsField(target) && !territories.Maps.ContainsKey(target))
        {
            Say($"select: territory {target} is not served; using {a.Territory}");
            target = a.Territory; atStart = false;
        }
        EnterTerritory(target);
        questHost?.OnTotoLogin(profile.Career.ClientQuests?.Active.GetValueOrDefault(66050));
        questHost?.OnManorLogin(profile.Career.ClientQuests?.Active.GetValueOrDefault(66337));
        if (sessionOnly is { } so && territory == target && territories.Maps.TryGetValue(target, out var soMap))
        {   // EnterTerritory used the first PopRange (the saved territory differs); stand at the saved point instead
            townFeet = new((float)so.X, (float)so.Y, (float)so.Z); townFacing = so.Facing;
            townArmed = soMap.Exits.All(e => !e.Contains(townFeet + new Vector3(0, 0.9f, 0)));
        }
        if (atStart && !fields.IsField(target) && m["startPos"] is JsonArray p && p.Count == 3)
        {
            townFeet = new((float)(double)p[0]!, (float)(double)p[1]!, (float)(double)p[2]!);
            townArmed = territories.Maps[target].Exits.All(e => !e.Contains(townFeet + new Vector3(0, 0.9f, 0)));
        }
        // E13 TEST AID (labelled): OF_TEST_TOWN_POS="x,y,z" puts a selected character at that town point (e.g. next to a quest NPC), since
        // walking there needs the owner's keys. Never set by Play-Original.
        if (!fields.IsField(target) && Environment.GetEnvironmentVariable("OF_TEST_TOWN_POS") is { Length: > 0 } tpos &&
            tpos.Split(',') is [var tx, var ty, var tz] && float.TryParse(tx, System.Globalization.CultureInfo.InvariantCulture, out var fx) &&
            float.TryParse(ty, System.Globalization.CultureInfo.InvariantCulture, out var fy) && float.TryParse(tz, System.Globalization.CultureInfo.InvariantCulture, out var fz))
        {
            townFeet = new(fx, fy, fz); townArmed = false;
            Say($"TEST AID OF_TEST_TOWN_POS: town position {tpos}");
        }
        if (fields.IsField(target) && Environment.GetEnvironmentVariable("OF_TEST_TERRITORY") is { Length: > 0 })
        {
            if (a.StartNearInstance != 0) MoveNearInstance(a.StartNearInstance);
            else if (a.StartNearMonster) MoveNearMonster();
        }
        RememberStart();
        var prog = TrackProgress(Career());
        shownLevel = prog?.Level ?? 1; shownExp = prog?.Experience ?? 0;
        Console.WriteLine($"CHARAMAKE selected {CharacterId} {Career().SelectedJobId} Lv{shownLevel} territory {territory} at ({townFeet.X:F2},{townFeet.Y:F2},{townFeet.Z:F2}) {(created ? "new" : "existing")}");
    }

    private readonly List<CombatEvent> events = [];
    private readonly List<(string? Id, object Msg)> deferredIntents = [];

    private object? DutyDefeat(FieldSpawn spawn, int nameId, FieldKillView? kill = null)
    {
        // Only confirmed deaths reach here. Retreats never enter the session receipt window.
        if (dutyHost?.Active == null || spawn.BNpcNameId != nameId) return null;
        if (dutyHost.Active.Duty.Cfc == 72) return LeviathanFieldDefeat(spawn, kill);
        if (dutyHost.Active.Duty.Cfc == 66) return MoogleFieldDefeat(spawn, kill);
        if (dutyHost.Active.Duty.Cfc == 77) return ThunderFieldDefeat(spawn, kill);
        if (dutyHost.Active is {Duty.Cfc:830,UltimaSecondPhase:false} trial &&
            trial.ExpectedUltima(nameId,spawn.InstanceId,spawn.BNpcBaseId))
        {
            if (!fields.OpenUltimaRoom(CharacterId,tick)) { Say("Ultima second arena unavailable"); return null; }
            if (fields.View(Career(),tick) is {} room)
                Emit(new {type="warp",x=room.Self.X,y=room.Self.Y,z=room.Self.Z,rot=room.Self.Facing,reason="ultima phase two"});
        }
        return dutyHost.OnInstanceDefeat(fields.TerritoryOf(CharacterId),nameId,false,tick,
            spawn.InstanceId,spawn.BNpcBaseId);
    }

    // Match the authoritative session receipts to combat events once, before any lane can
    // remove a dynamic quest actor. Unmatched, duplicate and stale events give no credit.
    internal static FieldWorlds.FieldDeath[] Defeated(IEnumerable<CombatEvent> observed, int territory,
        long serverTick, long combatTick, FieldWorlds.FieldDeath[] deaths)
    {
        if (deaths.Length == 0) return [];
        var available = new Dictionary<string, FieldWorlds.FieldDeath>(StringComparer.Ordinal);
        foreach (var d in deaths)
            if (d.Kill.TerritoryId == territory && d.Kill.Generation >= 0 && d.Spawn.Id == d.Kill.MonsterId &&
                d.Spawn.BNpcNameId == d.Kill.BNpcNameId && d.Spawn.Level == d.Kill.Level &&
                serverTick - d.Kill.Tick is 0 or 1)
                available[d.Kill.MonsterId] = d;
        var matched = new List<FieldWorlds.FieldDeath>();
        foreach (var e in observed)
        {
            if (e.Kind != "enemy-defeated" || e.TargetId is not { } id || !available.TryGetValue(id, out var d)) continue;
            // An instant hit may resolve one combat tick before Kill records the death.
            var combatAge = combatTick - e.Tick;
            if (combatAge < 0 || combatAge > serverTick - d.Kill.Tick + 1) continue;
            available.Remove(id);
            matched.Add(d);
        }
        return matched.ToArray();
    }

    internal static (int Level, int Rank, int Generation)? StoreDeath(FieldWorlds.FieldDeath death, int baseline)
    {
        var dead = death.Spawn;
        if (dead.Template.Id != dead.Id || dead.Level <= 0 || dead.Template.MaxHealth <= 0) return null;
        var rank = baseline > 0 ? Math.Clamp((int)Math.Round(dead.Template.MaxHealth / (double)baseline), 1, 9) : 1;
        return (death.Kill.Level, rank, death.Kill.Generation);
    }

    // One duty registration per attempt. All three hosts keep their own receipt sets across duty exits.
    internal static string KillReceiptKey(string id, int generation, int? instance) =>
        instance is int run ? $"duty/{run}/{id}-{generation}" : $"{id}-{generation}";

    private void Diff()
    {
        if (!fields.Present(CharacterId)) return;
        var identity = runs.FieldIdentityOf(Owner,CharacterId);
        var v = fields.ActorFrame(CharacterId, identity.DisplayName, tick);
        if (v is null) return;
        var world = fields.WorldOf(CharacterId);
        var snap = world.Snapshot();
        var seen = new HashSet<string>(StringComparer.Ordinal) { CharacterId };
        // E24 timing audit item 1: this diff's events are read before the HP pass so an HP change caused by a hit (not a DoT/HoT tick)
        // goes out marked reason=effect; the front applies it when the hit lands (bridge_front.py r_hp, HIT_DELAY_S)
        world.EventsSince(eventCursor, events);
        eventCursor = world.LastEventSequence;
        hitIds.Clear();
        foreach (var e in events)
            if (e.TargetId is { } hit && (e.Kind is "enemy-hit" ||
                e.Kind == "damage" && !(e.InstanceId ?? "").Contains(":dot:", StringComparison.Ordinal) ||
                e.Kind == "healed" && !e.Detail.StartsWith("hot:", StringComparison.Ordinal))) hitIds[hit] = e.InstanceId;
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
        // The escort has its own attempt identity and is never a party member.
        if (fields.MoogleEscortView(CharacterId) is { } escort)
        {
            seen.Add(escort.Id);
            Show(escort.Id, "escort", escort.X, escort.Y, escort.Z, escort.Facing, escort.Health, escort.MaxHealth, 0, 0, () => new
            {
                type = "spawn", kind = "escort", id = escort.Id, quest = escort.Quest, territory = escort.Territory,
                placement = escort.Placement, name = escort.Name, level = escort.Level,
                bnpcBase = escort.BNpcBaseId, bnpcName = escort.BNpcNameId, hp = escort.Health, hpMax = escort.MaxHealth,
                x = escort.X, y = escort.Y, z = escort.Z, rot = escort.Facing
            });
        }
        var confirmed = Defeated(events, v.TerritoryId, v.ServerTick, v.CombatTick,
            fields.TakeDefeats(CharacterId, world, v.ServerTick));
        int? dutyInstance = InDutyWorld ? dutyHost!.Active!.Instance : null;
        // A downed objective is still selectable, but never enters any kill/reward observer.
        if (confirmed.Length>0 && dutyInstance==null && questHost?.Batch is {} batch)
            confirmed=confirmed.Where(death =>
            {
                string target=death.Kill.MonsterId;
                if (!QuestHost.TryEventIdentity(target,out int questId,out int seq,out int instance)) return true;
                int item=batch.SubdueItem(questId,seq,instance);
                if (item<=0) return true;
                if (fields.HoldBatchSubdue(CharacterId,death,item) &&
                    v.Monsters.FirstOrDefault(m=>m.Id==target && m.Generation==death.Kill.Generation) is {} downed)
                    Emit(new {type="quest-downed", id=target, questId, seq, instance, subdueItem=item,
                        x=downed.X, y=downed.Y, z=downed.Z});
                return false;
            }).ToArray();
        // monsters
        foreach (var m in v.Monsters)
        {
            if (shown.TryGetValue(m.Id, out var old) && old.Generation != m.Generation) { Despawn(m.Id); }
            seen.Add(m.Id);
            int visibleHp=m.Health<=0 && fields.IsBatchSubdued(CharacterId,m.Id) ? 1 : m.Health;
            if (visibleHp <= 0 && !shown.ContainsKey(m.Id)) continue;
            Show(m.Id, "enemy", m.X, m.Y, m.Z, m.Facing, visibleHp, m.MaxHealth, 0, m.Generation, () => new
            {
                type = "spawn", id = m.Id, kind = "enemy", name = m.Name, bnpcName = m.BNpcNameId, bnpcBase = m.BNpcBaseId, level = m.Level,
                hp = visibleHp, hpMax = m.MaxHealth, x = m.X, y = m.Y, z = m.Z, rot = m.Facing, scale = m.ModelScale, aggro = m.Aggro,
                generation = m.Generation
            });
        }
        // combat events before removals, so a monster killed this tick still exists for its effect and death (read above)
        foreach (var e in events)
        {
            if (e.Kind=="enemy-defeated" && e.TargetId is {} id && fields.IsBatchSubdued(CharacterId,id)) continue;
            Translate(e,snap);
            NoteStatusEvent(e);
        }
        if (activities.HasObservers)
            foreach (var (kill, _) in confirmed)
                activities.Observe(new ActivityDefeat(v.TerritoryId, kill.BNpcNameId,
                    KillReceiptKey(kill.MonsterId, kill.Generation, dutyInstance), dutyInstance, identity.ActiveRunId));
        if (questHost is not null)
            foreach (var death in confirmed)
            {
                var (kill,spawn) = death;
                if (dutyInstance==null && spawn.IsExpansionObservation &&
                    questHost.OnWildDefeat(CharacterId,death) is {} observation) Emit(observation);
                if (dutyInstance==null && spawn.Id.StartsWith("qq",StringComparison.Ordinal) &&
                    questHost.OnBatchDefeat(CharacterId,death) is {} journal) Emit(journal);
                if (kill.TerritoryId is 397 or 401 &&
                    ExpansionFieldBridge.Credit(questHost,CharacterId,death,dutyInstance) is {} progress) Emit(progress);
                using var witness = jobEvents?.Observe(kill, spawn, CharacterId, dutyInstance);
                foreach (var questUpdate in questHost.OnEnemyDefeated(kill.BNpcNameId,
                    KillReceiptKey(kill.MonsterId, kill.Generation, dutyInstance), kill.MonsterId)) Emit(questUpdate);
            }
        if (dutyInstance.HasValue)
            foreach (var (kill, spawn) in confirmed)
                if (DutyDefeat(spawn, kill.BNpcNameId, kill) is { } ans)
                {
                    Console.WriteLine($"DUTY WORLD boss down {kill.BNpcNameId} (tick {tick})");
                    DutyAnswer(ans);
                    if (!InDuty) break;
                }
        if (inventory is not null)
            foreach (var (kill, _) in confirmed)
                if (inventory.OnEnemyDefeated(kill.BNpcNameId, KillReceiptKey(kill.MonsterId, kill.Generation, dutyInstance)) is { } dropped)
                    Emit(dropped);
        if (storeHost is not null && Environment.GetEnvironmentVariable("OF_STORE_CURRENCY") == "1")
            foreach (var death in confirmed)
                if (StoreDeath(death, FieldMonsterHpV3.For(a.ProjectRoot)?.Health(death.Kill.Level) ?? 0) is { } drop &&
                    storeHost.OnEnemyDefeated(drop.Level, drop.Rank,
                        KillReceiptKey(death.Kill.MonsterId, drop.Generation, dutyInstance)) is { } crystals)
                    Emit(crystals);
        foreach (var id in shown.Keys.Where(k => !seen.Contains(k)).ToList())
        {
            var s = shown[id];
            // let the death animation play; E24 timing audit item 2: the corpse time counts from the fall the front actually shows
            // (the lethal hit lands HitDelaySeconds after the rules settled it)
            if (s.Dead && tick - s.DeadAt < (long)((3 + HitDelaySeconds) * CombatWorld.TicksPerSecond)) continue;
            Despawn(id);
        }
        // player HP/MP
        if (snap.Actors.FirstOrDefault(p => p.Id == CharacterId) is { } me)
        {
            Show(CharacterId, "player", 0, 0, 0, 0, me.Health, me.MaxHealth, me.Mana, 0, null, me.MaxMana);
            // E6: the job gauge from the rules' own element state (the values used for damage and MP).
            // E19 (generic job gauge): every job's gauge resources (ActorSnapshot.Resources: kit gauges such as oath, beastGauge, lily,
            // bloodLily, aetherflow, repertoire), BLM Astral Soul and the Polyglot timer, and the tank stance flag. The front encodes the
            // ActorGauge 987 payload per ClassJob (work/lane-gauges/gauge_wire.json). The key leaves the timer out (the client ticks it).
            var res = me.Resources ?? new Dictionary<string, ResourceSnapshot>();
            var resKey = string.Join(",", res.Where(r => r.Key != "mana").OrderBy(r => r.Key, StringComparer.Ordinal).Select(r => $"{r.Key}={r.Value.Value}/{r.Value.Maximum}"));
            var g = (me.JobId, me.AstralFire, me.UmbralIce, me.UmbralHearts, me.Polyglot, me.Paradox, me.EnochianActive, me.ElementalMaximum, me.AstralSoul, me.TankStanceActive, resKey);
            if (g != shownGauge)
            {
                shownGauge = g;
                // Polyglot/Enochian timer: ms left of the 30 s window (ActionParam 27, MEASURED client max); the rules count progress up
                var polyMs = me.EnochianActive && me.PolyglotMaximum > 0
                    ? (int)Math.Clamp(30000 - me.PolyglotProgressTicks * 1000L / CombatWorld.TicksPerSecond, 0, 30000) : 0;
                Emit(new { type = "gauge", jobId = me.JobId, astralFire = me.AstralFire, umbralIce = me.UmbralIce, umbralHearts = me.UmbralHearts,
                    polyglot = me.Polyglot, paradox = me.Paradox, enochian = me.EnochianActive, elementalMaximum = me.ElementalMaximum,
                    astralSoul = me.AstralSoul, polyglotTimerMs = polyMs, tankStance = me.TankStanceActive,
                    resources = res.Where(r => r.Key != "mana").ToDictionary(r => r.Key, r => new[] { r.Value.Value, r.Value.Maximum }) });
            }
        }
        PlayerDownAndProgress(snap);
        EmitStatuses(snap);
        foreach (var intent in deferredIntents) Emit(intent.Msg);
        deferredIntents.Clear();
        // party
        var members = v.Companions.Select(c => new PartyEntry(c.Id, c.Name, c.JobId, CompanionLevel(c.Id, c.JobId))).ToArray();
        if (UpdateParty(ref lastParty, members)) Emit(new { type = "party", members });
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
            var hitBy = s.Hp != hp && hitIds.TryGetValue(id, out var hi) ? hi ?? "" : null;
            s.Hp = hp; s.Mp = mp; s.HpMax = hpMax; s.MpMax = mpMax;
            Emit(new { type = "hp", id, hp, hpMax, mp, mpMax, reason = hitBy is null ? null : "effect", inst = hitBy });
        }
    }

    private (string, int, int, int, int, bool, bool, int, int, bool, string) shownGauge = NoGauge;
    private static readonly (string, int, int, int, int, bool, bool, int, int, bool, string) NoGauge = ("", -1, 0, 0, 0, false, false, 0, 0, false, "");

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
    /// <summary>E24 element orbs: Astral Fire / Umbral Ice as Status 173-178, DEFAULT ON since batch 5 (frames e24-orbon50 vs e24-orboff50: the gauge
    /// alone draws no orbs around the character, the statuses do). OF_BLM_ELEMENT_STATUS=0 turns it off; test command `blmstatus on|off`.</summary>
    public bool BlmElementStatus { get; set; } = Environment.GetEnvironmentVariable("OF_BLM_ELEMENT_STATUS") != "0";
    /// <summary>E9: 火苗 (TC Status 165, 「下次詠唱大火焰時不需要詠唱時間也不會消耗MP」). MEASURED exe: the client's cost function
    /// (0x89679c -> 0x864be0(165) -> cost 0) and cast-time function (0x8952ee -> 0 s) make Fire III (Action 152) free and instant
    /// only while the player has this status. The rules' Firestarter (actor.Firestarter) was never shown: e8b intents 38-46 (Fire
    /// III, AF3, MP 3600 &lt; the client's 2000 x 2) got 「MP不足。」 (LogMessage 568).</summary>
    public const int FirestarterStatus = 165;
    public static readonly Dictionary<string, int> StanceStatus = new(StringComparer.Ordinal) { ["GLA"] = 79, ["PLD"] = 79, ["MRD"] = 91, ["WAR"] = 91, ["DRK"] = 743, ["GNB"] = 1833 };
    private readonly Dictionary<string, Dictionary<int, (long Until, string Source)>> eventStatuses = new(StringComparer.Ordinal);
    private readonly Dictionary<string, string> shownStatus = new(StringComparer.Ordinal);

    private static double GameplayNumber(AbilityDefinition ability, string key) =>
        ability.Gameplay.ValueKind == JsonValueKind.Object && ability.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;

    /// <summary>E20: ItemFood row of the active 進食 (48) status of the human player; EXP bonus from data/original-client/items/item-food.json.</summary>
    private int foodRow;
    private Dictionary<int, int>? foodExp;
    private int? FoodExperienceBonus(string id)
    {
        if (id != CharacterId || foodRow <= 0 || !fields.Present(id)) return null;
        if (!eventStatuses.TryGetValue(id, out var d) || !d.TryGetValue(48, out var st) || st.Until <= fields.WorldOf(id).Tick) return null;
        if (foodExp is null)
        {
            foodExp = [];
            var path = Path.Combine(a.ProjectRoot, "data", "original-client", "items", "item-food.json");
            if (File.Exists(path))
                foreach (var p in JsonDocument.Parse(File.ReadAllText(path)).RootElement.GetProperty("rows").EnumerateObject())
                    foodExp[int.Parse(p.Name)] = p.Value.GetProperty("expBonusPercent").GetInt32();
        }
        return foodExp.TryGetValue(foodRow, out var b) ? b : null;
    }

    /// <summary>
    /// E21 original-front-food-vit-v1: the VIT of the active 進食 (ItemFood BaseParam 3; relative = value % of the naked VIT up to max, else flat;
    /// HQ columns when the food was HQ) adds floor(VIT x K(L)) max HP (K of the original HP formula, level-health.json hpPerVit). Crit / DH /
    /// other food params have no combat stat in the rules (gap). OF_FOOD_VIT=0 disables.
    /// </summary>
    private bool foodHq;
    private string foodHpKey = "";

    // ------------------------------------------------------------------ E21 original-front-player-stats-v1 (owner 2026-12-08)
    // Never apply an instance's ceiling while queuing, after returning, or
    // during a transition to another world with a session still attached.
    private readonly Dictionary<int, ItemLevelSync> dutyItemCaps = [];
    private ItemLevelSync? CurrentItemSync() =>
        InDutyWorld && dutyHost?.Active is { } session && dutyHost.EquipmentSyncLimit is { } limitOf
            ? dutyItemCaps.GetValueOrDefault(limitOf(session.Duty)) : null;

    private PlayerStatPipeline? statPipeline;
    private bool statPipelineTried;
    private string lastStatsKey = "", fieldStatsKey = "";

    private Dictionary<int, JsonElement> FoodRows()
    {
        if (foodRows is null)
        {
            foodRows = [];
            var path = Path.Combine(a.ProjectRoot, "data/original-client/items/item-food.json");
            if (File.Exists(path))
                foreach (var p in JsonDocument.Parse(File.ReadAllBytes(path)).RootElement.GetProperty("rows").EnumerateObject())
                    foodRows[int.Parse(p.Name)] = p.Value.Clone();
        }
        return foodRows;
    }

    /// <summary>The player's stats now (PlayerStatPipeline: level, class, tribe, equipped gear, active food). Null when OF_PLAYER_STATS=0 or
    /// the tables are missing (then the E21 food-VIT fallback applies).</summary>
    private PlayerStatsResult? CurrentStats(long now)
    {
        if (Environment.GetEnvironmentVariable("OF_PLAYER_STATS") == "0") return null;
        var stats = OriginalStats();
        if (stats is null) return null;
        var profile = runs.GetCharacter(Owner, CharacterId);
        var career = profile.Career;
        var job = career.SelectedJobId;
        var lvl = stats.StatLevel(TrackProgress(career,job)?.Level ?? 1);
        if (fields.Present(CharacterId) && profile.Run is { } fieldRun)
        { job = fieldRun.JobId; lvl = stats.StatLevel(fieldRun.PermanentLevelAtEntry); }   // RunService already applied the field sync
        if (!stats.Knows(job, lvl)) return null;
        var (gear, tribe) = runs.EquippedGear(Owner, CharacterId);
        IReadOnlyList<FoodBonus>? food = null;
        var active = foodRow > 0 && eventStatuses.TryGetValue(CharacterId, out var d) && d.TryGetValue(48, out var st) && st.Until > now;
        if (active && Environment.GetEnvironmentVariable("OF_FOOD_VIT") != "0" && FoodRows().TryGetValue(foodRow, out var fr))
            food = PlayerStatPipeline.FoodOf(fr, foodHq);
        // E24 gear audit (a)2: a piece at condition 0 gives no stats (T3; re-included after a repair). Condition is per stack: the 15-tick
        // re-apply picks up KO wear and repairs (the stats key changes when a piece drops out)
        var rows = gear.Where(g => g.Condition > 0).Select(g => (Row: runs.FindItem(g.ItemId), g.Hq)).Where(g => g.Row is not null).Select(g => (g.Row!, g.Hq)).ToList();
        if (TestLevelGear(job, lvl) is { } levelGear) rows = levelGear;
        return stats.Compute(job, lvl, tribe, rows, food, CurrentItemSync());
    }

    /// <summary>E22 TEST AID (labelled; experiment saves only): OF_TEST_GEAR=level computes the stats with the level-typical recommended set
    /// of data/original-client/items/starter-and-progression.json (the set PacingChecks.Matrix uses) instead of the equipped items, so a
    /// live pacing run after `setlevel` measures ordinary at-level gear. The client's own equipment view is unchanged.</summary>
    private JsonDocument? progressionGear; private string? testGearLogged;
    private List<(ItemRow, bool)>? TestLevelGear(string job, int level)
    {
        if (Environment.GetEnvironmentVariable("OF_TEST_GEAR") != "level" ||
            !a.StateDir.Replace('\\', '/').Contains("/state/original-client-runs/", StringComparison.Ordinal)) return null;
        progressionGear ??= JsonDocument.Parse(File.ReadAllBytes(Path.Combine(a.ProjectRoot, "data/original-client/items/starter-and-progression.json")));
        if (!progressionGear.RootElement.GetProperty("classes").TryGetProperty(job, out var cls) || !cls.TryGetProperty("recommended", out var rec)) return null;
        var keys = rec.EnumerateObject().Select(p => int.Parse(p.Name)).Where(x => x <= level).ToList();
        if (keys.Count == 0) return null;
        var set = rec.GetProperty(keys.Max().ToString());
        var rows = set.GetProperty("slots").EnumerateObject().Select(x => runs.FindItem(x.Value.GetProperty("item").GetInt32()))
            .Where(r => r is not null).Select(r => (r!, false)).ToList();
        var tag = $"{job}/{level}/{keys.Max()}";
        if (tag != testGearLogged) { testGearLogged = tag; Console.WriteLine($"TEST AID OF_TEST_GEAR level: {job} Lv{level} stats use the recommended Lv{keys.Max()} set ({rows.Count} items)"); }
        return rows;
    }

    /// <summary>E21: apply the stats to the field actor (max HP with the naked reference for the damage scale, output scale, defence) and
    /// send them to the front (`stats` -> PlayerStats 337) whenever they change. Equip/unequip, food and level changes all pass here.</summary>
    private void ApplyPlayerStats(long now)
    {
        PlayerStatsResult? s;
        try { s = CurrentStats(now); }
        catch (Exception error) { Say("player stats: " + error.Message); return; }
        if (s is null) { ApplyFoodHp(now); return; }
        if (fields.Present(CharacterId))
        {
            var w = fields.WorldOf(CharacterId);
            var me = w.Snapshot().Actors.FirstOrDefault(x => x.Id == CharacterId);
            var fk = $"{s.Key}/{System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(w)}";
            if (me is { Health: > 0 } && (fk != fieldStatsKey || me.MaxHealth != s.MaxHp))
            {
                w.SetRealMaxHealth(CharacterId, s.MaxHp, s.ReferenceHp);
                w.SetPlayerStats(CharacterId, s.OutputScale, s.PhysicalTaken, s.MagicalTaken, s.GcdFactor);
                playerSpeedFactor = Math.Clamp(s.GcdFactor, 0.5, 1.5);   // replaces the legacy gear multipliers; E24: GCD factor now applied
                if (me.MaxHealth != s.MaxHp) Console.WriteLine($"TIMELINE player-stats max HP {me.MaxHealth}->{s.MaxHp} tick={now}");
                fieldStatsKey = fk;
            }
            ApplyCompanionStats(w, now);
        }
        if (s.Key == lastStatsKey) return;
        lastStatsKey = s.Key;
        Console.WriteLine($"TIMELINE player-stats {PlayerStatPipeline.Rule} {s.Key} HP {s.MaxHp} (naked {s.ReferenceHp}) WD {s.WeaponDamage} k {s.DamagePerPotency} " +
            $"output x{s.OutputScale} taken phys x{s.PhysicalTaken:0.00} mag x{s.MagicalTaken:0.00} gcd x{s.GcdFactor:0.000} {JsonSerializer.Serialize(s.Values)} tick={now}");
        Emit(new { type = "stats", jobId = s.Job, level = s.Level, values = s.Values });
    }
    /// <summary>E25 (E24 gap "companions have no stats, speed factor 1"; E25-B request R8): every companion takes the stats of the
    /// recommended set of its job at its (synced) run level, rule IC-GEAR-COMP-1 (implementation_choice, B's RecommendedGear in
    /// PlayerStatPipeline.cs): max HP, output scale, defence and the GCD/cast speed factor. OF_COMPANION_STATS=0 = E24 (leader rule, factor 1).</summary>
    private void ApplyCompanionStats(CombatWorld w, long now)
    {
        if (statPipeline is null || Environment.GetEnvironmentVariable("OF_COMPANION_STATS") == "0") return;
        if (!recommendedGearTried) { recommendedGearTried = true; recommendedGear = RecommendedGear.Load(a.ProjectRoot); }
        if (recommendedGear is null) return;
        var currentSync = CurrentItemSync();
        var hash = System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(w);
        foreach (var c in w.Snapshot().Actors.Where(x => x.Id != CharacterId && x.Health > 0))
        {
            // Bind stats to this active combat run. A dismissal followed by recruitment
            // can reuse the companion id and job in the same world.
            if (fields.CompanionRunLevel(CharacterId, c.Id, c.JobId, w, c.RunId) is not int active) continue;
            int lvl = statPipeline.StatLevel(active);
            var key = $"{c.JobId}/{lvl}/{hash}/{c.RunId}/{currentSync?.Limit ?? 0}";
            if (companionStatsKeys.TryGetValue(c.Id, out var k0) && k0 == key) continue;
            companionStatsKeys[c.Id] = key;
            PlayerStatsResult? st = null;
            try { if (statPipeline.Knows(c.JobId, lvl)) st = recommendedGear.Stats(statPipeline, c.JobId, lvl, runs.FindItem, currentSync); }
            catch (Exception error) { Console.WriteLine($"COMPANION gear {c.JobId} Lv{lvl}: {error.Message}"); }
            if (st is null) { Console.WriteLine($"COMPANION gear {c.JobId} Lv{lvl}: no recommended set (stats unchanged)"); continue; }
            w.SetRealMaxHealth(c.Id, st.MaxHp, st.ReferenceHp);
            w.SetPlayerStats(c.Id, st.OutputScale, st.PhysicalTaken, st.MagicalTaken, st.GcdFactor);
            var set = recommendedGear.For(c.JobId, lvl);
            Console.WriteLine($"COMPANION gear {c.JobId} Lv{lvl} set{set?.SetLevel} items={string.Join(",", set?.Slots.Values ?? [])} out={st.OutputScale} hp={st.MaxHp} " +
                $"gcd x{st.GcdFactor:0.000} tick={now}");
        }
    }
    private RecommendedGear? recommendedGear;
    private bool recommendedGearTried;
    private readonly Dictionary<string, string> companionStatsKeys = new(StringComparer.Ordinal);
    private JsonElement? levelHealthDoc;
    private Dictionary<int, JsonElement>? foodRows;
    private void ApplyFoodHp(long now)
    {
        if (Environment.GetEnvironmentVariable("OF_FOOD_VIT") == "0" || !fields.Present(CharacterId) || fields.LevelHealth is not { } lh) return;
        var view = runs.GetCharacter(Owner, CharacterId);
        if (view.Run is not { } run) return;
        var job = run.JobId;
        var extended = run.PermanentLevelAtEntry > 50 ? OriginalStats() : null;
        int lvl = extended?.StatLevel(run.PermanentLevelAtEntry) ?? Math.Clamp(run.PermanentLevelAtEntry, 1, 50);
        if (lvl > 50 && !extended!.Knows(job, lvl)) lvl = 50;
        var active = foodRow > 0 && eventStatuses.TryGetValue(CharacterId, out var d) && d.TryGetValue(48, out var st) && st.Until > now;
        var me = fields.WorldOf(CharacterId).Snapshot().Actors.FirstOrDefault(x => x.Id == CharacterId);
        if (me is null || me.Health <= 0) return;
        var key = $"{job}/{lvl}/{(active ? foodRow : 0)}/{foodHq}/{me.MaxHealth}";
        if (key == foodHpKey) return;
        var want = lh(job, lvl);
        var vit = 0;
        if (active && lvl > 50 && extended is not null)
        {
            if (FoodRows().TryGetValue(foodRow, out var row))
            {
                // Naked fallback only. Use the same VIT and HP formula without gear or tribe.
                var fed = extended.Compute(job, lvl, 0, [], PlayerStatPipeline.FoodOf(row, foodHq));
                vit = fed.Values["VIT"] - extended.BaseAttributes(job, lvl, 0)["VIT"];
                want = fed.MaxHp;
            }
        }
        else if (active)
        {
            levelHealthDoc ??= JsonDocument.Parse(File.ReadAllBytes(Path.Combine(a.ProjectRoot, "data/original-client/level-health.json"))).RootElement.Clone();
            if (foodRows is null)
            {
                foodRows = [];
                foreach (var p in JsonDocument.Parse(File.ReadAllBytes(Path.Combine(a.ProjectRoot, "data/original-client/items/item-food.json"))).RootElement.GetProperty("rows").EnumerateObject())
                    foodRows[int.Parse(p.Name)] = p.Value.Clone();
            }
            var doc = levelHealthDoc.Value;
            var nakedVit = (int)Math.Floor(doc.GetProperty("levelMain")[lvl - 1].GetInt32() * (doc.GetProperty("classJobVitModifier").TryGetProperty(job, out var vm) ? vm.GetInt32() : 100) / 100.0);
            if (foodRows.TryGetValue(foodRow, out var fr))
                foreach (var prm in fr.GetProperty("params").EnumerateArray().Where(x => x.GetProperty("baseParam").GetInt32() == 3))
                {
                    var v = prm.GetProperty(foodHq ? "valueHq" : "value").GetInt32(); var max = prm.GetProperty(foodHq ? "maxHq" : "max").GetInt32();
                    vit += prm.GetProperty("relative").GetBoolean() ? Math.Min(nakedVit * v / 100, max > 0 ? max : int.MaxValue) : v;
                }
            var role = doc.GetProperty("tanks").EnumerateArray().Any(t => t.GetString() == job) ? "tank" : "other";
            want += (int)Math.Floor(vit * doc.GetProperty("hpPerVit").GetProperty(role)[lvl - 1].GetDouble());
        }
        if (me.MaxHealth != want && fields.WorldOf(CharacterId).SetRealMaxHealth(CharacterId, want))
            Console.WriteLine($"TIMELINE food-vit max HP {me.MaxHealth}->{want} (food row {(active ? foodRow : 0)} VIT +{vit}) tick={now}");
        foodHpKey = $"{job}/{lvl}/{(active ? foodRow : 0)}/{foodHq}/{want}";
    }

    /// <summary>E20 owner item 8: Status 43 衰弱 after a raise or a return; 44 瀕死 when 衰弱 is still active (Status sheet rows, category 2,
    /// not removable: status-flags.json). Duration 100 s: INFERRED (no sheet column holds it); the stat penalty is not modelled (gap).</summary>
    public const int WeaknessStatus = 43, BrinkStatus = 44, WeaknessSeconds = 100;
    /// <summary>E21 original-front-weakness-output-v1 (implementation_choice; the TC Status rows 43/44 carry no stat numbers in the sheet we
    /// read): 衰弱 43 scales the player's damage and heal output to 0.75, 瀕死 44 to 0.5, otherwise 1. OF_WEAKNESS_OUTPUT=0 disables.</summary>
    private void ApplyConditionScale(long now)
    {
        if (!WeaknessOutputOn || !fields.Present(CharacterId)) return;
        var d = eventStatuses.GetValueOrDefault(CharacterId);
        var scale = d is not null && d.TryGetValue(BrinkStatus, out var b) && b.Until > now ? BrinkOutput
            : d is not null && d.TryGetValue(WeaknessStatus, out var w) && w.Until > now ? WeaknessOutput : 1.0;
        // set every sweep: a zone change or revive builds a fresh combat actor (scale 1) while the status persists
        if (fields.SetConditionScale(CharacterId, scale) && scale != lastConditionScale)
        {
            Console.WriteLine($"TIMELINE weakness output scale {scale:0.00} ({(scale == 1 ? "clear" : scale == BrinkOutput ? "brink 44" : "weakness 43")})");
            lastConditionScale = scale;
        }
    }
    private double lastConditionScale = 1;
    private static readonly bool WeaknessOutputOn = Environment.GetEnvironmentVariable("OF_WEAKNESS_OUTPUT") != "0";
    public const double WeaknessOutput = 0.75, BrinkOutput = 0.5;

    private readonly WeaknessClock weaknessClock = new(Environment.GetEnvironmentVariable("OF_WEAKNESS_CLOCK") == "1");

    private void ApplyWeakness(string why)
    {
        if (!fields.Present(CharacterId)) return;
        var now = weaknessClock.Now(true, WeaknessStatus, fields.WorldOf(CharacterId).Tick, tick);
        var d = eventStatuses.GetValueOrDefault(CharacterId);
        var id = WeaknessClock.Next(now, d?.GetValueOrDefault(WeaknessStatus).Until ?? 0, d?.GetValueOrDefault(BrinkStatus).Until ?? 0);
        if (id == BrinkStatus) d?.Remove(WeaknessStatus);
        AddEventStatus(CharacterId, id, now + WeaknessSeconds * CombatWorld.TicksPerSecond, CharacterId);
        Console.WriteLine($"TIMELINE death weakness status={id} {WeaknessSeconds}s ({why})");
    }

    /// <summary>E20 owner item 8: the client's return-to-home-point (Revive dialog, ClientTrigger 200 arg 8): stand up, then the normal
    /// travel return (home aetheryte; no home -> stand up in place, labelled). Inside a duty the duty host handles it (start of the duty).</summary>
    private void DeathReturn(string why)
    {
        if (!fields.Present(CharacterId) || !fields.HumanDown(CharacterId)) { Emit(new { type = "death-return-result", accepted = false, reason = "not-down" }); return; }
        if (InDutyWorld)
        {   // E24: inside a duty the return point is the duty's start (entrance), not the home aetheryte
            if (dutyRestartAt >= 0)
            {
                Emit(new { type = "death-return-result", accepted = false, reason = "duty-restart-pending" });
                return;
            }
            fields.ReviveHuman(CharacterId, tick);
            var en = DutyCheckpoint();
            fields.Relocate(CharacterId, FieldTerritory.Stand(fields.Territories[territory].Map.Collision, new Vector3((float)en[0], (float)en[1], (float)en[2])) ?? new Vector3((float)en[0], (float)en[1], (float)en[2]), 0, tick);
            ApplyWeakness("return " + why);
            if (fields.View(Career(), tick) is { } dv) Emit(new { type = "warp", x = dv.Self.X, y = dv.Self.Y, z = dv.Self.Z, rot = dv.Self.Facing, reason = "duty death return" });
            Console.WriteLine($"TIMELINE death-return ({why}) in duty: revived at the duty entrance");
            Emit(new { type = "death-return-result", accepted = true, moved = true, reason = "duty-entrance" });
            return;
        }
        fields.ReviveHuman(CharacterId, tick);
        ApplyWeakness("return " + why);
        object? ans = null;
        if (travelHost is not null && !InDuty)
        {
            deathReturning = true;
            try { ans = travelHost.Handle(new JsonObject { ["type"] = "travel-op", ["op"] = "return", ["commit"] = true, ["ctx"] = 0L, ["ko"] = true }); }
            catch (Exception ex) { Console.WriteLine($"TIMELINE death-return travel failed: {ex.Message}"); ans = null; }   // e20-edr: stand up in place, never stuck
            finally { deathReturning = false; }
        }
        var e = ans is null ? default : JsonSerializer.SerializeToElement(ans, json);
        var moved = ans is not null && e.TryGetProperty("accepted", out var acc) && acc.ValueKind == JsonValueKind.True;
        Console.WriteLine($"TIMELINE death-return ({why}) revived; return {(ans is null ? "not attempted" : JsonSerializer.Serialize(ans, json))}");
        Emit(new { type = "death-return-result", accepted = true, moved, reason = moved ? "home-point" : ans is null ? "in-place" : "in-place " + e.GetProperty("reason").GetString() });
        if (moved) ArriveIfMoved(ans!, "death return", true, Career().TownLocation);
    }
    private bool deathReturning;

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
        ApplyConditionScale(weaknessClock.Now(true, WeaknessStatus, now, tick));
        if (now % 15 == 0) ApplyPlayerStats(now);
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
            // E24 gauge audit 2: CombatWorld.ActorStatuses (bard songs 2216-2218, Hawk's Eye 3861, Raging Strikes 125, bind, ward) never went through
            // EffectStatuses; send every one that carries a TC Status id
            foreach (var st in actor.Statuses ?? [])
                if (st.SourceStatusId is > 0 and var sid && st.ExpiresAt > now) Add(actor.Id, sid, st.ExpiresAt, st.SourceId);
            // E24 gauge audit 7 (owner: the orbs circling THM/BLM are from the original game): OF_BLM_ELEMENT_STATUS (default on since E24 batch 5; =0
            // off) sends Astral Fire I-III 173-175 / Umbral Ice I-III 176-178 by stack (TC Status rows with StatusLoopVFX 11-16 -> VFX 140-145
            // dk10ht_fir0c..ice2c) for every shown THM/BLM actor, player and companions; removed at 0. Whether 7.3 PvE draws the orbs from the
            // gauge alone for the local player, and whether the status icon is shown in the original, is OPEN.
            if (BlmElementStatus)
            {
                if (actor.AstralFire > 0) Add(actor.Id, 172 + Math.Min(3, actor.AstralFire), 0, actor.Id);
                else if (actor.UmbralIce > 0) Add(actor.Id, 175 + Math.Min(3, actor.UmbralIce), 0, actor.Id);
            }
            if (actor.Thunderhead) Add(actor.Id, ThunderheadStatus, 0, actor.Id);
            if (actor.Firestarter) Add(actor.Id, FirestarterStatus, 0, actor.Id);
            if (actor.LucidUntil > now) Add(actor.Id, 1204, actor.LucidUntil, actor.Id);
            // E19: tank stance as its TC Status (work/lane-gauges gauge-wire.md 3: the gauge's stance gem reads the status registry):
            // 79 鋼鐵信念 (GLA/PLD), 91 守護 (MRD/WAR), 743 深惡痛絕 (DRK), 1833 王家之盾 (GNB)
            if (actor.TankStanceActive && StanceStatus.TryGetValue(actor.JobId, out var stance)) Add(actor.Id, stance, 0, actor.Id);
        }
        foreach (var (target, d) in eventStatuses)
            foreach (var (status, (until, source)) in d)
                if (until > weaknessClock.Now(target == CharacterId, status, now, tick)) Add(target, status, until, source);
        foreach (var id in shown.Keys.Append(CharacterId).Distinct().ToList())
        {
            var l = lists.GetValueOrDefault(id) ?? [];
            var key = string.Join(";", l.OrderBy(x => x.Status).Select(x => $"{x.Status}:{x.Source}:{x.Until / CombatWorld.TicksPerSecond}"));
            if (shownStatus.GetValueOrDefault(id, "") == key) continue;
            shownStatus[id] = key;
            Emit(new { type = "status", id, statuses = l.OrderBy(x => x.Status).Select(x => new { statusId = x.Status, seconds = x.Until <= 0 ? 0 : Math.Round((x.Until - weaknessClock.Now(id == CharacterId, x.Status, now, tick)) / (double)CombatWorld.TicksPerSecond, 1), source = x.Source }).ToArray() });
        }
        foreach (var gone in eventStatuses.Keys.Where(k => !shown.ContainsKey(k) && k != CharacterId).ToList()) eventStatuses.Remove(gone);
    }

    private void Despawn(string id) { shown.Remove(id); Emit(new { type = "despawn", id }); }

    public const int MoveTicks = CombatWorld.TicksPerSecond / 5;

    private int CompanionLevel(string id, string jobId)
    {
        if (fields.CompanionRunLevel(CharacterId, id, jobId) is int active) return active;
        // Legacy UI fallback only. Never use the leader's career to equip a missing actor.
        int level = TrackProgress(Career())?.Level ?? 1;
        int cap = fields.TerritoryOf(CharacterId) is int here ? fields.LevelSync.GetValueOrDefault(here) : 0;
        return cap > 0 ? Math.Min(level, cap) : level;
    }

    internal int CareerLevelForTest() => TrackProgress(Career())?.Level ?? 1;

    // Synthetic host checks only. Exercise UpdateCombatState on an actual party instead
    // of calling the duty-op "wipe" command (which never schedules a field restart).
    internal void PrimeWipeHistoryForTest()
    {
        if (!a.SelfTest || InDuty) throw new InvalidOperationException("Expected an idle test bridge.");
        while (fields.DutyWipes.Count < 32) fields.DutyWipes.Add((CharacterId, tick));
    }

    internal bool DefeatDutyPartyForTest()
    {
        if (!a.SelfTest || !InDutyWorld || !DutyNext("all")) return false;
        var here = fields.TerritoryOf(CharacterId);
        if (!fields.InCombatNow(CharacterId) && !fields.DirectorMobs(CharacterId)
            .Where(m => !m.Dead && !m.Held)
            .Any(m => fields.EngageFar(CharacterId, $"m{here}.{m.InstanceId}", tick))) return false;
        var combat = fields.WorldOf(CharacterId);
        var party = combat.Snapshot().Actors;
        if (party.Count != 4) return false;
        foreach (var actor in party) combat.SetHealthForTestAid(actor.Id, 0);
        Tick();
        return fields.PartyAlive(CharacterId).Alive == 0;
    }

    internal bool CheckPartyLevelsForTest(int cap)
    {
        if (!fields.Present(CharacterId)) return false;
        var world = fields.WorldOf(CharacterId);
        var members = world.Snapshot().Actors;
        var player = members.SingleOrDefault(m => m.Id == CharacterId);
        var party = members.Where(m => m.Id != CharacterId).ToArray();
        return player is not null && world.ActorRunLevel(player.Id, player.JobId, player.RunId)==cap &&
            party.Length == 3 && party.All(m =>
            fields.CompanionRunLevel(CharacterId, m.Id, m.JobId, world, m.RunId) is int active &&
            active == cap && world.ActorRunLevel(m.Id, m.JobId, m.RunId) == cap &&
            CompanionLevel(m.Id, m.JobId) == active &&
            fields.CompanionRunLevel(CharacterId, m.Id, m.JobId, world, m.RunId + "-stale") is null &&
            fields.CompanionRunLevel(CharacterId, m.Id, m.JobId + "-other") is null &&
            fields.CompanionRunLevel(m.Id, m.Id, m.JobId) is null);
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
                if (a.Roam)
                {
                    fields.SyncClientPosition(CharacterId, startFeet, startFacing);
                    Emit(new { type = "warp", x = startFeet.X, y = startFeet.Y, z = startFeet.Z, rot = startFacing, reason = "revived: return to the start point" });
                    Say($"player revived: returned to the start point {startFeet}");
                }
                // E11 (original-front-manual-move-v1, implementation_choice): without roaming the host never moves the player; the
                // rules revive in place, where the client already stands
                else Say("player revived in place");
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
        EmitLevelIfChanged(career, profile, "kill");
    }

    /// <summary>The `level` message (front: UpdateClassInfo / EXP chat line) when the shown level or EXP changed. E22 (quest-wire P6): also
    /// called after a quest completion, in town too (before, only the field kill path sent it, so quest EXP never showed in town).</summary>
    private void EmitLevelIfChanged(Career career, CharacterView profile, string source)
    {
        if (TrackProgress(career) is {} jp && (jp.Level != shownLevel || jp.Experience != shownExp))
        {
            var gained = jp.Level == shownLevel ? jp.Experience - shownExp : 0;
            if (source != "kill") Console.WriteLine($"TIMELINE level-shown after {source}: Lv{shownLevel}->{jp.Level} exp {shownExp}->{jp.Experience} gained {gained}");
            Emit(new { type = "level", jobId = career.SelectedJobId, level = jp.Level, oldLevel = shownLevel, exp = jp.Experience,
                expToNext = RunService.CareerExperienceToNext(jp.Level), gained, rule = "career-xp: RunService.CareerExperienceToNext (project); per kill original-front-exp-v3 (monster level, level gap, food EXP bonus) on dataset spawns, else 40 (FieldMonsterRules.CareerExperience)" });
            if (jp.Level != shownLevel) Say($"level {shownLevel} -> {jp.Level} ({career.SelectedJobId})");
            if (jp.Level != shownLevel && profile.Run is { OriginalKit: true } kitRun &&
                kitRun.Abilities.Keys.Any(k => catalog.Ability(k).MinPermanentLevel > shownLevel && catalog.Ability(k).MinPermanentLevel <= jp.Level))
                Say($"original kit at Lv{kitRun.PermanentLevelAtEntry}: {string.Join(",", kitRun.Abilities.Keys.Where(k => catalog.Ability(k).MinPermanentLevel > shownLevel && catalog.Ability(k).MinPermanentLevel <= jp.Level))} learned (no draft)");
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
                (e.Kind is "cast-retargeted" or "confirm-retargeted" or "client-refused-target" or "damage" ? $" target={e.TargetId}" : ""));   // E24: damage lines name the target (per-cast pacing log)
        // E24 timing audit item 6/9: companion actions in the rules log (cast length and GCD cadence measurable per ally)
        if (e.ActorId is { } allyId && allyId.StartsWith("companion-", StringComparison.Ordinal) && e.Kind is "cast-started" or "damage" or "utility-used" or "healed")
            Console.WriteLine($"TIMELINE ally-{(e.Kind == "cast-started" ? "cast" : e.Kind == "utility-used" ? "utility" : e.Kind == "healed" ? "heal" : "damage")} {allyId} {e.AbilityId} action={e.SourceActionId} " +
                (e.Kind == "cast-started" && e.ResolvesAt is { } ar && e.CastStartedAt is { } ac ? $"cast={(ar - ac) / (double)CombatWorld.TicksPerSecond:0.000} " : "") +
                $"amount={e.Amount} tick={e.Tick} hostT={Now():F3} target={e.TargetId}");
        if (e.ActorId == CharacterId && e.Kind == "damage" && e.AbilityId is CombatWorld.AutoAttackId or CombatWorld.AutoShotId)
            Console.WriteLine($"TIMELINE auto {e.ActorId} target={e.TargetId} amount={e.Amount} tick={e.Tick} hostT={Now():F3}");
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
                // E25: never inside a duty instance (a boss reset to full HP because the human's client refused it, self-test MEASURED:
                // 銳牙夸爾 at 29 % -> disengage -> 100 % every 40 s); the party keeps fighting it
                if (e.ActorId == CharacterId && !InDutyWorld && e.TargetId is { } refusedId && RefusedTargetGivesUp(refusedId, tick) &&
                    fields.Present(CharacterId) && fields.DisengageUnreachable(CharacterId, refusedId, tick))
                {   // E22 (e22-pcnj2 MEASURED: m153.2299756, 8 refusals over 38 s, the only engaged monster, no damage): drop it, next engage
                    roamSkip[refusedId] = tick + 180 * CombatWorld.TicksPerSecond;
                    nextEngageTick = Math.Min(nextEngageTick, tick + 1);
                    Console.WriteLine($"TIMELINE disengage-client-refused {refusedId} after {RefusedTargetLimit} refusals tick={tick} hostT={Now():F3}");
                }
                break;
            case "cast-started":
            {
                var seconds = e.ResolvesAt is { } r && e.CastStartedAt is { } s0 ? (r - s0) / (double)CombatWorld.TicksPerSecond : 0;
                if (e.ActorId == CharacterId && SheetCastSeconds(e.SourceActionId) is { } sheetCast && sheetCast > 0)
                {
                    // E24 timing audit items 5/9: the client's expected cast is sheet x speed factor x (state: 1, 0.5 AF3/UI3, 0.85 Ley Lines,
                    // 0 instant); a rules cast shorter than every state-adjusted expectation means the rules would resolve before the client
                    var expected = sheetCast * playerSpeedFactor;
                    var known = new[] { 1.0, 0.5, 0.85, 0.425 }.Any(f => Math.Abs(seconds - expected * f) <= 0.05 || seconds >= expected * f - 0.05 && f == 1.0);
                    Console.WriteLine($"CLIENTCAST {e.InstanceId} action={e.SourceActionId} rules={seconds:0.000} sheet={sheetCast:0.0} speed={playerSpeedFactor:0.000} expected={expected:0.000} hostT={Now():F3}");
                    if (seconds > 0 && !known)
                        Console.WriteLine($"TIMELINE cast-shorter-than-client {e.InstanceId} {e.AbilityId} rules={seconds:0.000} expected={expected:0.000} tick={e.Tick}");
                }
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
                deferredIntents.Add((e.InstanceId, new { type = "intent", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, target = e.TargetId,
                    instance = e.InstanceId, gcd = e.Detail == "gcd", sheetCastSeconds = SheetCastSeconds(e.SourceActionId), hostT = Now() }));
                Console.WriteLine($"TIMELINE intent {e.InstanceId} {e.AbilityId} action={e.SourceActionId} {e.Detail} tick={e.Tick} hostT={Now():F3}");
                break;
            case "client-refused":
                // E9 (rule client-refusal-lockout-v1): the client did not perform this ability N times in a row; the rules choose others
                Emit(new { type = "log", text = $"client-refused {e.AbilityId} action {e.SourceActionId} x{e.Amount} ({e.Detail}): not offered for {CombatWorld.ClientRefusalBlockSeconds} s" });
                Console.WriteLine($"TIMELINE client-refused {e.InstanceId} {e.AbilityId} action={e.SourceActionId} count={e.Amount} reason={e.Detail} tick={e.Tick}");
                break;
            case "cast-intent-expired":
                // E11 (e11-c3 intent 64): an intent created and expired in the same diff is not sent at all (it used to reach the client
                // queue after its own expiry and came back as "no request")
                if (deferredIntents.RemoveAll(d => d.Id == e.InstanceId) > 0)
                { Console.WriteLine($"TIMELINE intent-expired {e.InstanceId} {e.AbilityId} {e.Detail} (same diff, not sent) tick={e.Tick}"); break; }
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
            case "raise-offered" when e.TargetId == CharacterId:
                // E23: the raise waits for the player's answer; the bridge shows the original prompt (status 148, raiser = source)
                Emit(new { type = "raise", id = e.TargetId, source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, hp = e.Amount, offer = true });
                Console.WriteLine($"TIMELINE raise-offered to the player by {e.ActorId} ({e.AbilityId}) hp {e.Amount}");
                break;
            case "raise-declined" when e.ActorId == CharacterId:
                Console.WriteLine("TIMELINE raise-declined by the player (stays down; return dialog)");
                break;
            case "raised":
                // E7 (RoleRotation healers): the raised actor stands up in the client; the HP is the rules' value after the raise
                Emit(new { type = "raise", id = e.TargetId, source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, hp = e.Amount });
                if (e.TargetId is { } up && shown.TryGetValue(up, out var us)) { us.Dead = false; us.Hp = e.Amount; }
                if (e.TargetId == CharacterId) ApplyWeakness("raised by " + e.ActorId);
                break;
            case "actor-revived" when e.ActorId != CharacterId && shown.TryGetValue(e.ActorId, out var rv) && rv.Dead:
                // E11 (e10g gap 5): the out-of-combat rest revives a downed ally (FieldWorlds rest, no healer action); the client stands
                // it up through the same raise presentation as a healer's raise (no source action)
                Emit(new { type = "raise", id = e.ActorId, source = (string?)null, actionId = 0, ability = "field-rest", hp = e.Amount });
                rv.Dead = false; rv.Hp = e.Amount;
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
                // E25 monster skills: the TC action id of the data kit (0 = old definitions -> 7 攻擊 as before)
                Emit(new { type = "effect", source = e.ActorId, actionId = e.SourceActionId > 0 ? e.SourceActionId : 7, ability = e.AbilityId, instance = e.InstanceId,
                    target = e.TargetId, amount = e.Amount, heal = false });
                break;
            case "enemy-telegraph":
            {
                // E25: ActorCast carries the TC action (the client draws the Action sheet omen) at the footprint origin, facing the footprint
                // direction (rules == omen geometry); instant actions (cast 0) send no ActorCast.
                var secs = e.ResolvesAt is { } rr ? (rr - e.Tick) / (double)CombatWorld.TicksPerSecond : 1.5;
                var fp = e.AttackFootprint;
                Emit(new { type = "cast", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, target = e.TargetId,
                    castSeconds = e.SourceActionId > 0 && secs < 0.2 ? 0 : secs, instance = e.InstanceId,
                    castPos = fp is null ? null : new[] { fp.Origin.X, fp.Origin.Y, fp.Origin.Z },
                    rot = fp is null ? (double?)null : Math.Atan2(fp.Direction.X, fp.Direction.Z), shape = fp?.Shape });
                if (e.SourceActionId > 0 && secs >= 0.2)
                    Console.WriteLine($"MOBSKILL cast {e.ActorId} action {e.SourceActionId} {e.AbilityId} {fp?.Shape} r={fp?.Radius:F1} {secs:F1}s origin ({fp?.Origin.X:F1},{fp?.Origin.Z:F1}) -> {e.TargetId}");
                break;
            }
            case "enemy-attack-resolved" when e.SourceActionId > 0:
            {
                // E25 dodge evidence: who was inside at cast end; a cast that hit nobody still plays its animation (Effect without targets)
                var hit = e.Detail.StartsWith("hit:") ? e.Detail[4..] : "";
                var fp = e.AttackFootprint;
                var me = snap?.Actors.FirstOrDefault(x => x.Id == CharacterId);
                var dist = me is not null && fp is not null ? me.Position.Distance(fp.Origin) : -1;
                if (fp is not null && fp.ResolvesAt - fp.StartedAt >= CombatWorld.TicksPerSecond / 5)
                    Console.WriteLine($"MOBSKILL resolve {e.ActorId} action {e.SourceActionId} {fp.Shape} r={fp.Radius:F1} hit=[{hit}] player {(hit.Split(',').Contains(CharacterId) ? "INSIDE" : "outside")} dist {dist:F1}");
                if (hit.Length == 0 && fp is not null && fp.ResolvesAt - fp.StartedAt >= CombatWorld.TicksPerSecond / 5)
                    Emit(new { type = "effect", source = e.ActorId, actionId = e.SourceActionId, ability = e.AbilityId, instance = e.InstanceId,
                        target = e.ActorId, amount = 0, heal = false, miss = true });
                break;
            }
            case "status-inflicted":
                Console.WriteLine($"MOBSKILL status {e.ActorId} action {e.SourceActionId} -> {e.TargetId} {e.Detail} {e.Amount / 10.0:F0}s");
                break;
            case "enemy-defeated":
                if (e.TargetId is { } dead && shown.TryGetValue(dead, out var d)) { d.Dead = true; d.DeadAt = tick; d.Hp = 0; }
                Emit(new { type = "death", id = e.TargetId, killer = e.ActorId });
                break;
            case "actor-downed":
                Emit(new { type = "death", id = e.ActorId, killer = e.TargetId });
                // E21 original-front-death-durability-v1 (T3: 2 % per KO), the human only; OF_KO_DURABILITY=0 switches it off
                if (e.ActorId == CharacterId && Environment.GetEnvironmentVariable("OF_KO_DURABILITY") != "0" &&
                    inventory?.OnPlayerKo($"ko-{e.Tick}-{e.Sequence}") is { } worn)
                { Emit(worn); Console.WriteLine($"TIMELINE ko durability -2% on equipped gear tick={e.Tick}"); }
                break;
        }
    }

    // City walks have no field world to flush. Never replace an instance return point
    // or a pending transfer with coordinates from the previous zone.
    private void FlushCityPosition()
    {
        var owner = townPositionOwner;
        townPositionOwner = null;
        if (owner is null || owner != CharacterId || !clientReady || InDuty || qbInstance?.Current is not null ||
            fields.Present(CharacterId) || Career().TownLocation?.TerritoryId != territory) return;
        runs.SaveTownLocation(Owner, CharacterId, new TownLocation(territory,
            Math.Round(townFeet.X, 3), Math.Round(townFeet.Y, 3), Math.Round(townFeet.Z, 3), Math.Round(townFacing, 4)));
    }

    // One exit path for EOF, explicit close and failed sends. No instance can
    // keep earning progress after its controlling connection has gone away.
    internal bool CloseFrontSession()
    {
        lock (gate)
        {
            questHost?.ResetMoogleEscort();
            questHost?.ArtisanHandIns?.Invalidate();
            questHost?.Batch?.Reset();
            activities.ResetSession();
            FlushCityPosition();
            clientReady = false;
            outbox.Clear();
            bool stop = a.Seconds <= 0 || dutyHost?.Active is not null || qbInstance?.Current is not null ||
                contestAttempt is not null || contestVictory is not null;
            dutyHost?.CancelPendingFieldTrial();
            DiscardQuestContest();
            return stop;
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
        TcpClient? client = null; NetworkStream? stream = null; var buf = new byte[65536];
        var input = new LocalJsonLines(m =>
        {
            if ((string?)m["type"] == "bye") throw new IOException("bye");
            try { lock (gate) Handle(m); }
            catch (Exception error) when (error is not IOException)
            {
                // Neither the message nor exception text may be logged here. Both can contain player data.
                Console.WriteLine($"HANDLE ERROR {error.GetType().Name}");
            }
        }, reason => Console.WriteLine($"FRONT rejected {reason}"));
        bool Disconnect()
        {
            Console.WriteLine("FRONT closed");
            client?.Dispose();
            client = null;
            stream = null;
            input.Reset();
            return CloseFrontSession();
        }
        var output = new BatchWriter();
        var next = watch.Elapsed;
        try
        {
            while (a.Seconds <= 0 || (DateTime.UtcNow - started).TotalSeconds < a.Seconds)
            {
                if (client is null && listener.Pending())
                {
                    client = listener.AcceptTcpClient(); client.NoDelay = true; stream = client.GetStream();
                    input.Reset();
                    lock (gate)
                    {
                        questHost?.ResetMoogleEscort();
                        questHost?.ArtisanHandIns?.ResetSession();
                        questHost?.HwJobs?.Reset(); questHost?.Batch?.Reset();
                        activities.ResetSession();
                    }
                    Console.WriteLine("FRONT connected");
                }
                if (stream is not null)
                {
                    try
                    {
                        // Also observe an orderly EOF when no payload bytes are pending.
                        while (client!.Client.Poll(0, SelectMode.SelectRead))
                        {
                            var n = stream.Read(buf, 0, buf.Length);
                            if (n <= 0) throw new IOException("closed");
                            input.Push(buf.AsSpan(0, n));
                        }
                    }
                    catch (Exception ex) when (ex is IOException or SocketException)
                    {
                        if (Disconnect()) break;
                        continue;
                    }
                }
                var now = watch.Elapsed;
                var steps = 0;
                while (now >= next && steps++ < 6) { lock (gate) Tick(); next += period; }
                if (now - next > TimeSpan.FromSeconds(1)) next = now;  // fell behind: do not spiral
                try { output.Flush(outbox, gate, stream); }
                catch (Exception ex) when (ex is IOException or SocketException)
                {
                    if (Disconnect()) break;
                    continue;
                }
                Thread.Sleep(2);
            }
        }
        finally { listener.Stop(); client?.Dispose(); }
    }

    public void Dispose()
    {
        questHost?.ArtisanHandIns?.Invalidate();
        DiscardQuestContest();
        try { fields?.PersistAll(tick); } catch (Exception) { }
        try { FlushCityPosition(); }
        finally { runs?.Dispose(); }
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
        Console.WriteLine("STUDY nav " + b.StudyNavCounters());
        Console.WriteLine($"STUDY player intents {msgs.Count(m => (string?)m["type"] == "intent" && (string?)m["source"] == b.CharacterId)}, longest stall with an engaged monster {longestIdle}s, " +
            "client-refused " + msgs.Count(m => (string?)m["type"] == "log" && ((string?)m["text"] ?? "").StartsWith("client-refused", StringComparison.Ordinal)));
        foreach (var l in b.Log.Where(t => t.Contains("recruit") || t.Contains("refused") || t.Contains("allies")).Take(8)) Console.WriteLine("  LOG " + l);
        foreach (var l in msgs.Where(m => (string?)m["type"] == "log").Select(m => (string?)m["text"]).Where(t => t is not null && t.Contains("tank.")).Distinct().Take(8))
            Console.WriteLine("  " + l);
    }

    // Real trial catalog and quest handlers with a simulated world outcome, no sockets.
    private static void CheckBetrayal(string root, string tmp, Action<bool,string> check)
    {
        var keys=new[]{"OF_SCENES_NEW","OF_QUEST_VARS","OF_QUEST_BATTLE","OF_DUTY","OF_QB_PROMPT","OF_QB_BIND","OF_QB_WIRE"};
        var old=keys.ToDictionary(k=>k,k=>Environment.GetEnvironmentVariable(k));
        try
        {
            foreach(var k in keys)
                Environment.SetEnvironmentVariable(k,k switch {"OF_QUEST_BATTLE"=>"instance","OF_QB_BIND" or "OF_QB_WIRE"=>"",_=>"1"});
            var playable=Path.Combine(root,"data/original-client/quests/playable.json");
            var merged=QuestTrial.Resolve(playable,root,tmp,[66005],_=>{});
            var quests=QuestCatalog.LoadTrial(merged,playable);
            var service=new RunService(JobData.LoadManifest(Path.Combine(root,"data/jobs")),Path.Combine(tmp,"qb29-career.json"));
            service.AttachItems(ItemCatalog.Load(Path.Combine(root,"data/original-client/items/items.json")),StarterData.Load(root));
            service.AttachQuests(quests);
            int serial=0, zone=134;
            Operation Op(string kind="step")=>new($"qb29-{kind}-{++serial}","owner","character");
            service.CreateCharacter(Op(),"MRD");
            service.GrantCareerExperience(Op(),"MRD",Enumerable.Range(1,8).Sum(RunService.CareerExperienceToNext));
            service.QuestGrant(Op(),[66004]);
            var table=QuestBattleInstanceDef.Load(Path.Combine(root,"data/original-client/quest-battles/instance-bindings.json"));
            var instance=new QuestBattleInstanceHost(table,quests,service,Op,_=>{},new HashSet<string>())
            {
                DutyOn=()=>true, SourceTerritory=()=>zone, EnterWorld=(_,_,_)=>(null,new QuestBattleSpot(zone,0,0,0,0))
            };
            var station=new StationTrial(new(false,StationTrial.BattleInstance),quests,service,Op,_=>{}) { Instance=instance };
            var host=new QuestHost(service,Op,_=>{}) { LimsaBetrayalTrial=true, CurrentTerritory=()=>zone,
                StationBattleEnter=station.BattleEnter, StationBattleCheck=station.BattleCheck };
            bool Send(string op, int npc=1002647, int layout=3949674, int qb=29)
            {
                var msg=new JsonObject {["type"]="quest-op",["op"]=op,["questId"]=66005,["npc"]=npc,
                    ["instance"]=layout,["questBattleId"]=qb,["won"]=true,["choice"]=0,["seq"]=op=="talk"?Stage():0};
                return (bool?)JsonSerializer.SerializeToNode(host.Handle(msg))?["accepted"]==true;
            }
            int Stage()=>service.GetQuestSnapshot(Op()).Active.Single(e=>e.Quest==66005).Seq;
            check(Send("accept",1002626) && Send("talk",1002633) && Send("talk",1002645) &&
                  !Send("battle-check") && Send("talk",1002646) && Stage()==4,"QB29: briefings reach prompt 4");
            zone=128;
            check(!Send("battle-check") && !Send("battle-enter"),"QB29: no entry from Limsa city");
            zone=134;
            check(!Send("talk") && !Send("battle-result") && !Send("battle-check",1002648) &&
                  !Send("battle-enter",layout:3949676) && !Send("battle-enter",qb:15) && Send("battle-check") &&
                  instance.Current==null && Stage()==4,"QB29: only exact prompt and placement can proceed; no direct credit");
            foreach(var outcome in new[]{"lost","timeout","abandoned","won"})
            {
                bool win=outcome=="won";
                check(Send("battle-enter") && instance.Current?.Def is {Cfc:333,TerritoryTypeId:272} &&
                      !Send("battle-enter") && !Send("battle-result") && Stage()==4,"QB29: start with no credit before "+outcome);
                var result=instance.Result(outcome);
                check(result.HasValue && result.Value.Quest.Count==(win?1:0) && result.Value.Quest.All(x=>x.Accepted && x.Entry is {Quest:66005,Seq:6})
                    && instance.Result("won")==null && instance.Return()!=null && Stage()==(win?6:4),
                    "QB29: single result and return for "+outcome);
            }
            check(!Send("battle-enter") && Send("talk",1002626) && Stage()==7 &&
                  Send("talk",1002626) && Stage()==255 && !Send("complete",1000972),"QB29: report requires return to city");
            zone=128;
            check(Send("complete",1000972) && !Send("complete",1000972),"QB29: one Baderon reward");
        }
        catch(Exception ex) { check(false,"QB29: "+ex.Message); }
        finally { foreach(var (k,v) in old) Environment.SetEnvironmentVariable(k,v); }
    }

    private static void CheckStoreDeath(Action<bool, string> check, string root)
    {
        const string id = "m102.301";
        var dead = new FieldSpawn(id, 301, "test", 111, "sample", 222, 44, default, 0, "passive",
            0, 0, 40, 30, 0, null, 1, 1, new EnemyDefinition(id, "sample", default, 50_000), "synthetic");
        var hit = new CombatEvent(8, 25, "enemy-defeated", "player", id, null, 0, 0, null);
        var kill = new FieldKillView(90, id, 111, "sample", 44, 102, 2);
        (int Level, int Rank, int Generation)? TestDeath(CombatEvent e, int territory, long tick, long combat,
            FieldKillView[] kills, FieldSpawn? spawn, int baseline)
        {
            if (spawn == null) return null;
            var matches = Bridge.Defeated([e], territory, tick, combat,
                kills.Select(k => new FieldWorlds.FieldDeath(k, spawn)).ToArray());
            return matches.Length == 1 ? Bridge.StoreDeath(matches[0], baseline) : null;
        }
        (int Level, int Rank, int Generation)? Drop(FieldSpawn? spawn, int baseline = 2010) =>
            TestDeath(hit, 102, 90, 25, [kill], spawn, baseline);
        check(Drop(dead) == (44, 9, 2) && Drop(dead, 0) == (44, 1, 2),
            "store death uses placement HP, clamps rank and keeps the no-table fallback");
        check(Drop(dead with { Template = dead.Template with { MaxHealth = 100 } }) == (44, 1, 2) &&
            Drop(dead with { Template = dead.Template with { MaxHealth = 4020 } }) == (44, 2, 2),
            "store death lower bound and intermediate rank");
        check(TestDeath(hit, 102, 91, 27, [kill with { Generation = 1, Tick = 1 }, kill], dead, 2010) == (44, 9, 2) &&
            TestDeath(hit, 102, 91, 25, [kill], dead, 2010) == (44, 9, 2),
            "store death current generation across diff interval, instant casts and paused combat");
        check(Drop(null) is null && Drop(dead with { Id = "m102.302" }) is null &&
            Drop(dead with { BNpcNameId = 112 }) is null && Drop(dead with { Level = 45 }) is null &&
            TestDeath(hit, 101, 90, 25, [kill], dead, 2010) is null &&
            TestDeath(hit, 102, 90, 25, [], dead, 2010) is null,
            "store death rejects live or absent placement, wrong identity, level, territory and absent kill");
        check(TestDeath(hit, 102, 92, 25, [kill], dead, 2010) is null &&
            TestDeath(hit, 102, 89, 25, [kill], dead, 2010) is null &&
            TestDeath(hit, 102, 90, 50, [kill], dead, 2010) is null &&
            TestDeath(hit with { Kind = "damage" }, 102, 90, 25, [kill], dead, 2010) is null,
            "store death rejects stale or future records, delayed events from old spawns and damage events");
        var skills = JobData.LoadManifest(Path.Combine(root,"data/jobs"));
        var world = new CombatWorld(skills);
        var window = new FieldWorlds.DefeatWindow("player", world);
        var hits = new List<CombatEvent>();
        for (int i = 0; i < 20; i++)
        {
            string target = i == 0 ? "qq-first" : $"m102.{i}";
            var spawn = dead with { Id = target, Template = dead.Template with { Id = target } };
            window.Record(spawn, 90, 102, 2, "defeated");
            hits.Add(hit with { TargetId = target });
        }
        window.Record(dead, 90, 102, 2, "retreat");
        hits.Add(hit);
        hits.Add(hits[0]);
        check(window.Recent.Count == 16 && window.Recent[0].MonsterId == "m102.4" &&
            window.Take("other", world, 91).Length == 0 &&
            window.Take("player", new CombatWorld(skills), 91).Length == 0,
            "display history capped, wrong character and other world cannot drain receipts");
        var batch = Bridge.Defeated(hits, 102, 91, 26, window.Take("player", world, 91));
        check(batch.Length == 20 && batch[0].Kill.MonsterId == "qq-first" &&
            batch.All(d => d.Kill.MonsterId != id && Bridge.StoreDeath(d, 2010) == (44, 9, 2)) &&
            batch.Select(d => d.Kill.MonsterId).Distinct().Count() == 20 &&
            window.Take("player", world, 91).Length == 0 && window.Recent.Count == 16,
            "twenty simultaneous kills including first dynamic spawn, no retreat or duplicate credit");
        window.Record(dead, 92, 102, 3, "defeated");
        check(window.Take("player", world, 94).Length == 0, "undrained kills expire after two ticks");
    }

    public static int Run(Args a)
    {
        var dir = Path.Combine(Path.GetTempPath(), "of-selftest-" + Guid.NewGuid().ToString("N")[..8]);
        var fails = 0; var checks = 0;
        void Check(bool ok, string what) { checks++; if (!ok) fails++; Console.WriteLine((ok ? "PASS " : "FAIL ") + what); }
        CheckStoreDeath(Check, a.ProjectRoot);
        DutyDifficultyHost.SelfTest(a.ProjectRoot, Check);
        ExpansionDutyHost.SelfTest(a.ProjectRoot, Check);
        LeveActivity.SelfTest(a.ProjectRoot, dir, Check);
        HuntActivity.SelfTest(a.ProjectRoot, dir, Check);
        CollectionActivity.SelfTest(a.ProjectRoot, dir, Check);
        RetainerActivity.SelfTest(a.ProjectRoot, dir, Check);
        CompanyActivity.SelfTest(a.ProjectRoot, dir, Check);
        CosmeticsActivity.SelfTest(a.ProjectRoot, dir, Check);
        AchievementActivity.SelfTest(a.ProjectRoot, dir, Check);
        WeatherActivity.SelfTest(a.ProjectRoot, dir, Check);
        LocalJsonLines.SelfTest(Check);
        JobEventBridge.SelfTest(a.ProjectRoot, dir, Check);
        FateActivity.SelfTest(a.ProjectRoot, dir, Check);
        BlueBookActivity.SelfTest(a.ProjectRoot, dir, Check);
        AppearanceActivity.SelfTest(a.ProjectRoot, dir, Check);
        FishingActivity.SelfTest(a.ProjectRoot, dir, Check);
        CardsActivity.SelfTest(a.ProjectRoot, dir, Check);
        SaucerGamesActivity.SelfTest(a.ProjectRoot, dir, Check);
        var receipts = new HashSet<string>(StringComparer.Ordinal);
        Check(Bridge.KillReceiptKey("m102.301", 2, null) == "m102.301-2" &&
            receipts.Add(Bridge.KillReceiptKey("m102.301", 2, 1)) &&
            !receipts.Add(Bridge.KillReceiptKey("m102.301", 2, 1)) &&
            receipts.Add(Bridge.KillReceiptKey("m102.301", 2, 2)) &&
            receipts.Add(Bridge.KillReceiptKey("m102.301", 3, 2)),
            "kill deduplication follows duty instance and generation, preserving overworld keys");
        var repeatedDeaths = new[] { 1, 1, 2, 2, 3, 3 }.Select(instance =>
            Bridge.KillReceiptKey("same-placement", 0, instance)).ToArray();
        Check(repeatedDeaths.Distinct(StringComparer.Ordinal).Count() == 3 &&
            !repeatedDeaths.Contains(Bridge.KillReceiptKey("same-placement", 0, null)),
            "three duty visits admit the same placement once each without consuming its field key");
        var firstSeed=Bridge.VisitSequence("fixed");
        var replaySeed=Bridge.VisitSequence("fixed");
        var visits=Enumerable.Range(0,4).Select(_=>firstSeed()).ToArray();
        Check(visits[0]=="fixed" && visits.Distinct().Count()==4 &&
            visits.SequenceEqual(Enumerable.Range(0,4).Select(_=>replaySeed())),
            "replay preserves the first field seed and gives each later visit a distinct operation identity");
        Bridge.PartyEntry[] previousParty = [];
        var sampleAlly = new Bridge.PartyEntry("ally", "sample", "GLA", 18);
        Check(Bridge.UpdateParty(ref previousParty, [sampleAlly]) &&
            !Bridge.UpdateParty(ref previousParty, [sampleAlly]) &&
            Bridge.UpdateParty(ref previousParty, [sampleAlly with { level = 17 }]) &&
            Bridge.UpdateParty(ref previousParty, [sampleAlly with { level = 17, jobId = "MRD" }]) &&
            Bridge.UpdateParty(ref previousParty, []) && !Bridge.UpdateParty(ref previousParty, []),
            "party updates on synced level, job or departure even with reused ids, no unchanged repeats");
        // E26-intro: a switch set in the launching shell must not reach the self-test bridges; the intro block sets it itself (restored at the end)
        var introShell = Environment.GetEnvironmentVariable(IntroTourTable.Switch);
        Environment.SetEnvironmentVariable(IntroTourTable.Switch, null);
        var exitShell = Environment.GetEnvironmentVariable(OpeningExitData.Switch);     // E26-cutflags: same rule; OpeningExitChecks sets it itself
        Environment.SetEnvironmentVariable(OpeningExitData.Switch, null);
        var rangeShell = Environment.GetEnvironmentVariable(QuestRangeTable.Switch);     // E26-ranges: same rule; RangeRoomChecks sets both itself
        Environment.SetEnvironmentVariable(QuestRangeTable.Switch, null);
        var roomShell = Environment.GetEnvironmentVariable(RoomWarpHost.Switch);
        Environment.SetEnvironmentVariable(RoomWarpHost.Switch, null);
        // E25: every monster kit of data/original-client/monster-skills.json passes the engine's attack validation (a bad row would
        // throw in AddEnemy on the first pull of that monster in a live run)
        if (MonsterSkillTable.Read(Path.Combine(a.ProjectRoot, MonsterSkillTable.RelativePath)) is { } mst)
        {
            var kits = mst.AllKits().ToArray();
            var bad = kits.SelectMany(k => k.Kit.Where(x => !(x.TelegraphSeconds >= 0.01 && x.RecoverySeconds > 0 && x.Radius > 0 && x.InnerRadius >= 0 &&
                x.InnerRadius < x.Radius && x.AngleDegrees is > 0 and <= 360 && x.DamagePercent >= 0 && x.ActionId > 0 &&
                new[] { "circle", "cone", "donut", "line", "single" }.Contains(x.Shape))).Select(x => $"{k.Name}/{k.Base}:{x.Id}")).ToArray();
            Check(kits.Length >= 300 && bad.Length == 0 && kits.All(k => k.Kit.Count(x => x.IsAuto) == 1),
                $"E25 monster kits valid: {kits.Length} kits, {kits.Sum(k => k.Kit.Count)} attacks, bad [{string.Join(",", bad.Take(5))}]");
        }
        else Check(false, "E25 monster-skills.json missing");
        // E8: a simulated client for client-timed casts: every player intent is answered by its own request (confirm) after
        // ClientLagTicks, as the front does when the client's 473 arrives. Records the per-cast timeline for the checks below.
        const int ClientLagTicks = 4;
        long stepTick = 0, clientBusyUntil = 0; var seqN = 100;
        var due = new List<(long At, JsonObject M)>();
        var timeline = new List<(string Kind, long Tick, string Id)>();
        int intentOrderViolations = 0, intentSteps = 0;
        // E11 study (OF_STUDY_NATIVE=1): the fake client follows the host's "moveto" in a straight line at run speed (6 m/s, the
        // e10e client reports: ~1.95 m per 0.33 s) on the rules' mover, and reports its position every 10 ticks, as the client does
        var fakeNative = Environment.GetEnvironmentVariable("OF_STUDY_NATIVE") == "1";
        Vector3? walkTo = null, fakeFeet = null; long fakeReportAt = 0;
        List<JsonObject> Step(Bridge bb)
        {
            stepTick++;
            if (fakeNative && walkTo is { } wt)
            {
                fakeFeet ??= bb.StudyPlayerFeet();
                if (fakeFeet is { } ff)
                {
                    var d = new Vector3(wt.X - ff.X, 0, wt.Z - ff.Z); var len = d.Length();
                    if (len > 0.05f && bb.StudyMove(ff, d / len * MathF.Min(len, 6f / CombatWorld.TicksPerSecond)) is { } nf) fakeFeet = nf;
                    if (stepTick >= fakeReportAt)
                    {
                        fakeReportAt = stepTick + 10;
                        bb.Handle(new JsonObject { ["type"] = "pos", ["x"] = (double)fakeFeet.Value.X, ["y"] = (double)fakeFeet.Value.Y, ["z"] = (double)fakeFeet.Value.Z, ["rot"] = 0.0 });
                    }
                }
            }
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
                if (fakeNative && t == "moveto") { walkTo = new Vector3((float)(double)m["x"]!, (float)(double)m["y"]!, (float)(double)m["z"]!); fakeFeet ??= bb.StudyPlayerFeet(); }
                if (fakeNative && t == "movestop") { walkTo = null; fakeFeet = null; }
                if (fakeNative && t == "warp") fakeFeet = null;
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
        using (var b = new Bridge(a with { StateDir = dir, TestCareerLevel = a.TestCareerLevel > 0 ? a.TestCareerLevel : 24, NativeMove = a.NativeMove || fakeNative }))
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
            // E16 task 1: melee stand-off (E15) must not change THM / ranged play: every ranged job keeps the E14 numbers
            // (roam stand 18 m, approach stand 16 m, reach 20 m, 0.7 s delay, 10 s block are the E14 constants of Approach/Roam)
            var ranged = new[] { "THM", "BLM", "CNJ", "WHM", "ACN", "SMN", "SCH", "ARC", "BRD" };
            var meleeJobs = new[] { "GLA", "PLD", "MRD", "WAR", "LNC", "DRG", "PGL", "MNK", "ROG", "NIN" };
            Check(ranged.All(j => b.StudyRange(j) == (16.0, 20.0, false)) && Bridge.RoamStandOff == 18 && Bridge.ApproachStandOff == 16 &&
                  Bridge.ApproachReach == 20 && Bridge.ApproachDelaySeconds == 0.7,
                "E16: ranged jobs keep the E14 stand-off (16/20 m, roam 18 m, 0.7 s): " + string.Join(" ", ranged.Select(j => $"{j}={b.StudyRange(j)}")));
            Check(meleeJobs.All(j => b.StudyRange(j) == (Bridge.MeleeStandOff, Bridge.MeleeReach, true)),
                "E16: melee jobs stand 2.0 m / reach 2.6 m: " + string.Join(" ", meleeJobs.Select(j => $"{j}={b.StudyRange(j).Melee}")));
            Check(!Bridge.ApproachAllowed(100, 200, "m1", "m1") && Bridge.ApproachAllowed(100, 200, "m1", "m2") && Bridge.ApproachAllowed(200, 200, "m1", "m1")
                  && Bridge.ApproachAllowed(100, 200, null, "m1"),
                "E22 S152 P3: the approach block holds for the same monster only");
            {
                var t0 = 1_000_000L;
                Check(!b.StudyRefusedTarget("rt1", t0) && !b.StudyRefusedTarget("rt1", t0 + 100) && b.StudyRefusedTarget("rt1", t0 + 200) &&
                      !b.StudyRefusedTarget("rt2", t0) && !b.StudyRefusedTarget("rt2", t0 + 2000) && !b.StudyRefusedTarget("rt2", t0 + 4000),
                    "E22: a client-refused target is given up after 3 refusals within 40 s (not when spread out)");
            }
            Check(Bridge.SegmentMatches(new Vector3(0, 0, 0), new Vector3(5, 1, 0), new Vector3(1, 0, 1), new Vector3(5.5f, 1, 0.5f)) &&
                  !Bridge.SegmentMatches(new Vector3(0, 0, 0), new Vector3(5, 1, 0), new Vector3(4, 0, 0), new Vector3(5, 1, 0)) &&
                  !Bridge.SegmentMatches(new Vector3(0, 0, 0), new Vector3(5, 1, 0), new Vector3(0, 0, 0), new Vector3(8, 1, 0)),
                "E22 S152 P1: a remembered blocked segment matches only from the same spot to the same end");
            b.Handle(new JsonObject { ["type"] = "ready" });
            // E6: a solo stretch first (the player alone lands its own Blizzards: element state -> gauge), then recruit
            var solo = new List<JsonObject>();
            var soloSeconds = int.TryParse(Environment.GetEnvironmentVariable("OF_SELFTEST_SOLO_SECONDS"), out var ss) ? ss : 15;   // E8: longer solo study runs
            for (var i = 0; i < 60 * soloSeconds; i++) solo.AddRange(Step(b));
            Check(solo.Any(m => (string?)m["type"] == "effect" && (string?)m["source"] == b.CharacterId && (int?)m["amount"] > 0), "solo: the player's own spell lands");
            // Owner 2026-12-08 original kit: Fire and Blizzard are both owned, so the opener may enter Astral Fire instead of Umbral Ice
            // (the draft-era check required Blizzard-only Umbral Ice). The gauge must carry whichever element the rules set.
            Check(solo.Any(m => (string?)m["type"] == "gauge" && ((int)m["umbralIce"]! > 0 || (int)m["astralFire"]! > 0)), "solo: job gauge message carries the rules' element (AF or UI): " +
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
                if (Environment.GetEnvironmentVariable("OF_STUDY_SOLO") != "1") b.Handle(new JsonObject { ["type"] = "command", ["name"] = Environment.GetEnvironmentVariable("OF_STUDY_RECRUIT") is { Length: > 0 } rc ? rc : "recruit" });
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
            // E11 (original-front-manual-move-v1): a client position report outside the host's own move/snap windows is the human
            // walking: taken as truth, counted, no warp back
            for (var i = 0; i < 4 * CombatWorld.TicksPerSecond; i++) b.Tick();
            b.Drain();
            if (b.StudyPlayerFeet() is { } f0)
            {
                var walked = f0 + new Vector3(1.2f, 0, 0);
                b.Handle(new JsonObject { ["type"] = "pos", ["x"] = (double)walked.X, ["y"] = (double)walked.Y, ["z"] = (double)walked.Z, ["rot"] = 1.57 });
                var after = b.StudyPlayerFeet();
                b.Tick(); b.Tick();
                var back = b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).Where(m => (string?)m["type"] is "warp" or "moveto").ToList();
                Check(b.ManualWalks == 1 && after is { } af && Vector3.Distance(new Vector3(af.X, 0, af.Z), new Vector3(walked.X, 0, walked.Z)) < 0.3 && back.Count == 0 && b.ManualPaused,
                    $"E11 manual walk taken as truth, no warp/moveto back, automatic movement paused (walks {b.ManualWalks}, at {after}, back {back.Count})");
                // e11-c1: the client repeats the same point (standing still) while the rules position is elsewhere -> not a walk
                for (var i = 0; i < 2 * CombatWorld.TicksPerSecond; i++) b.Tick();
                b.StudyPlaceRulesPlayer(walked + new Vector3(0, 0, 0.9f));
                b.Handle(new JsonObject { ["type"] = "pos", ["x"] = (double)walked.X, ["y"] = (double)walked.Y, ["z"] = (double)walked.Z, ["rot"] = 1.57 });
                var still = b.StudyPlayerFeet();
                Check(b.ManualWalks == 1 && still is { } st && Vector3.Distance(new Vector3(st.X, 0, st.Z), new Vector3(walked.X, 0, walked.Z)) < 0.3,
                    $"E11 a repeated still client report against a stale rules position is adopted, not a manual walk (walks {b.ManualWalks}, at {still})");
                // a walking client reports every ~0.33 s: a changed point 0.33 s after the previous report is a walk again
                for (var i = 0; i < CombatWorld.TicksPerSecond / 3; i++) b.Tick();
                var step2 = walked + new Vector3(0, 0, 1.0f);
                b.Handle(new JsonObject { ["type"] = "pos", ["x"] = (double)step2.X, ["y"] = (double)step2.Y, ["z"] = (double)step2.Z, ["rot"] = 1.57 });
                Check(b.ManualWalks == 2, $"E11 a changed point 0.33 s after the previous report is a manual walk (walks {b.ManualWalks})");
            }
            else Check(false, "E11 manual walk: player absent");
            // E11: the lane's additive `gap-closed` kind is accepted (one log line, no exception, nothing else emitted)
            b.Drain();
            b.TranslateForTest(new CombatEvent(0, 0, "gap-closed", "ally-t", "m1", "war.onslaught", 1250, 7386, null));
            var gap = b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            Check(gap.Count == 1 && (string?)gap[0]["type"] == "log" && ((string?)gap[0]["text"])!.Contains("12.50 m"),
                "E11 gap-closed event tolerated and logged: " + string.Join(" ", gap.Select(m => m.ToJsonString())));
            {
                // E12 (original-front-native-path-v2): a placement 90+ m away is reached over several regional graphs (partial hops)
                var (d0, d1, hops) = b.StudyFarRoute(90);
                Check(d0 >= 90 && d1 < d0 - 40 && hops.Split(',').Length >= 2 && !hops.Contains("Pending"),
                    $"E12 far route crosses regional graphs: {d0:F1} m -> {d1:F1} m over hops [{hops}]");
            }
            foreach (var g in all.Where(m => (string?)m["type"] == "despawn").GroupBy(m => (string?)m["id"]).OrderByDescending(g => g.Count()).Take(3))
                Console.WriteLine($"  despawn {g.Key} x{g.Count()}");
            Check(all.Where(m => (string?)m["type"] == "despawn").GroupBy(m => (string?)m["id"]).All(g => g.Count() <= 3), "no spawn/despawn flapping");
            Console.WriteLine($"counts: cast={Count("cast")} effect={Count("effect")} hp={Count("hp")} move={Count("move")} death={Count("death")} despawn={Count("despawn")} log={Count("log")}");
            foreach (var m in all.Where(m => (string?)m["type"] is "log").Take(10)) Console.WriteLine("  " + m.ToJsonString());
            Check(Count("cast") > 0 && all.Any(m => (string?)m["type"] == "cast" && (string?)m["source"] == b.CharacterId), "player auto-cast from the rules");
            Check(Count("effect") > 0, "effects");
            {
                // E24 (owner, e24-dsas6): while the player watches a cutscene nobody acts (front 'scene on' / 'scene off')
                b.Drain();
                b.Handle(new JsonObject { ["type"] = "command", ["name"] = "scene on" });
                for (var i = 0; i < CombatWorld.TicksPerSecond * 8; i++) b.Tick();
                var held = b.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
                Check(b.InScene && !held.Any(m => (string?)m["type"] is "cast" or "effect" or "intent" or "death" || (string?)m["type"] == "hp" && (string?)m["reason"] == "effect"),
                    "E24 scene hold: 8 s with no cast / effect / intent / hit HP / death (" + string.Join(",", held.Select(m => (string?)m["type"]).Distinct()) + ")");
                b.Handle(new JsonObject { ["type"] = "command", ["name"] = "scene off" });
                Check(!b.InScene, "E24 scene hold released by 'scene off'");
                // E28 event-abort-cleanup (spec 4.3): `event-abort` reason command ends a scene hold; the quest log stays byte-identical;
                // an unknown reason is logged and ignored (the hold stays)
                b.Drain();
                b.Handle(new JsonObject { ["type"] = "quest-sync" });
                var qBefore = string.Join("\n", b.Drain().Where(l => l.Contains("\"quest-state\"", StringComparison.Ordinal)));
                b.Handle(new JsonObject { ["type"] = "command", ["name"] = "scene on" });
                b.Handle(new JsonObject { ["type"] = "event-abort", ["reason"] = "bogus", ["handler"] = 0x1021f });
                var keptByUnknown = b.InScene;
                b.Handle(new JsonObject { ["type"] = "event-abort", ["reason"] = "command", ["handler"] = 0x1021f, ["questId"] = 66079, ["scene"] = 3 });
                var endedByCommand = !b.InScene;
                b.Handle(new JsonObject { ["type"] = "command", ["name"] = "scene on" });
                b.Handle(new JsonObject { ["type"] = "event-abort", ["reason"] = "zone", ["handler"] = 0x1021f });
                var keptByZone = b.InScene;
                b.Handle(new JsonObject { ["type"] = "command", ["name"] = "scene off" });
                b.Drain();
                b.Handle(new JsonObject { ["type"] = "quest-sync" });
                var qAfter = string.Join("\n", b.Drain().Where(l => l.Contains("\"quest-state\"", StringComparison.Ordinal)));
                Check(keptByUnknown && endedByCommand && keptByZone && qBefore.Length > 0 && qBefore == qAfter,
                    $"E28 event-abort: unknown reason ignored (hold kept {keptByUnknown}), command ends the scene hold ({endedByCommand}), zone leaves it to ZoneChanged ({keptByZone}), quest-state identical ({qBefore.Length} chars)");
            }
            // E24 timing audit item 1: an HP drop caused by a hit is marked for the front's hit delay (DoT ticks are not)
            var hitHp = all.Count(m => (string?)m["type"] == "hp" && (string?)m["reason"] == "effect");
            Check(hitHp > 0, $"E24 hit HP marked reason=effect ({hitHp} of {Count("hp")} hp messages)");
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
        // E16 lane-duty merge (OF_DUTY=1, code only): start -> the field world is frozen while in the instance -> leave -> a 'zone' arrival
        // at the launch territory (same territory too), and the default host (no OF_DUTY) refuses duty ops.
        {
            // GrantTestLevel and the fixed test nonce deliberately key off the
            // last directory component, even under a temporary self-test root.
            // Keep every independent fixture under that contract.
            var dutyDir = Path.Combine(dir, "duty");
            var before = Environment.GetEnvironmentVariable("OF_DUTY");
            List<JsonObject> D(Bridge bb) => bb.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            try
            {
                Environment.SetEnvironmentVariable("OF_DUTY", null);
                using (var off = new Bridge(a with { StateDir = Path.Combine(dutyDir, "of-selftest-off"), TestCareerLevel = 24 }))
                {
                    off.Load(); off.Handle(new JsonObject { ["type"] = "hello" }); D(off);
                    off.Handle(new JsonObject { ["type"] = "duty-op", ["ctx"] = 1L, ["op"] = "register", ["cfc"] = 4 });
                    Check(D(off).Any(m => (string?)m["type"] == "duty-result" && (string?)m["reason"] == "duty-disabled"), "E16: without OF_DUTY=1 duty ops are refused (duty-disabled)");
                }
                Environment.SetEnvironmentVariable("OF_DUTY", "1");
                Environment.SetEnvironmentVariable("OF_DUTY_COMBAT", "0");   // E24: the E16 hold path stays available (opt-out)
                using var db = new Bridge(a with { StateDir = Path.Combine(dutyDir, "of-selftest-on"), TestCareerLevel = 24 });
                db.Load(); db.Handle(new JsonObject { ["type"] = "hello" }); db.Handle(new JsonObject { ["type"] = "ready" });
                var hello = D(db);
                var launch = hello.First(m => (string?)m["type"] == "entered");
                for (var i = 0; i < 20; i++) db.Tick();
                D(db);
                db.Handle(new JsonObject { ["type"] = "command", ["name"] = "duty start 4" });
                var enter = D(db).FirstOrDefault(m => (string?)m["type"] == "duty-result" && (string?)m["action"] == "enter");
                Check(enter is not null && (int)enter["territory"]! == 1036 && enter["party"]!.AsArray().Count == 4 && db.InDuty,
                    "E16: duty start 4 -> enter Sastasha (1036) with a party of 4, host in duty: " + enter?.ToJsonString());
                db.Handle(new JsonObject { ["type"] = "pos", ["x"] = 999.0, ["y"] = 0.0, ["z"] = 999.0, ["rot"] = 0.0 });
                for (var i = 0; i < 60; i++) db.Tick();
                var during = D(db);
                Check(!during.Any(m => (string?)m["type"] is "spawn" or "move" or "effect" or "intent" or "cast" or "hp"),
                    "E16: the launch field world is frozen in the duty (no spawn/move/effect/intent): " + string.Join(",", during.Select(m => (string?)m["type"]).Distinct()));
                db.Handle(new JsonObject { ["type"] = "command", ["name"] = "duty clear" });
                db.Handle(new JsonObject { ["type"] = "command", ["name"] = "duty leave" });
                var after = D(db);
                var zone = after.FirstOrDefault(m => (string?)m["type"] == "zone");
                Check(after.Any(m => (string?)m["type"] == "duty-result" && (string?)m["action"] == "award") && zone is not null &&
                      (int)zone["territory"]! == (int)launch["territory"]! && !db.InDuty &&
                      Math.Abs((double)zone["x"]! - 999.0) > 1.0 && Math.Abs((double)zone["z"]! - 999.0) > 1.0,
                    "E16: clear -> award, leave -> 'zone' arrival back at the launch territory and spot (the 999/999 instance report was not applied): " + zone?.ToJsonString());
                var award = after.FirstOrDefault(m => (string?)m["type"] == "duty-result" && (string?)m["action"] == "award");
                Check(award is not null && (long?)award["exp"] == 23500 && after.Any(m => (string?)m["type"] == "level"),
                    "E22: Sastasha clear awards InstanceContent 4 InstanceClearExp 23500 and sends the level message: " + award?.ToJsonString());
            }
            catch (Exception ex) { Check(false, "E16 duty self-test threw " + ex.GetType().Name + ": " + ex.Message); }
            finally { Environment.SetEnvironmentVariable("OF_DUTY", before); Environment.SetEnvironmentVariable("OF_DUTY_COMBAT", null); }
            // E24 duty combat world (duty-instance-map-v1): the rules simulate Sastasha itself: party of 4 (3 recruited), BNpcName-bound placements,
            // bosses fought with the normal combat rules (TEST AID 'duty next bosses' moves the party), final boss -> clear award, leave -> launch.
            try
            {
                Environment.SetEnvironmentVariable("OF_DUTY", "1");
                using var dw = new Bridge(a with { StateDir = Path.Combine(dutyDir, "of-selftest-world"), TestCareerLevel = 24 });
                dw.Load(); dw.Handle(new JsonObject { ["type"] = "hello" }); dw.Handle(new JsonObject { ["type"] = "ready" });
                var hello = D(dw);
                var levelBeforeDuty=dw.CareerLevelForTest();
                Check(levelBeforeDuty==24, $"CFC4 isolated character reached Lv24 before sync (actual {levelBeforeDuty})");
                var launch = hello.First(m => (string?)m["type"] == "entered");
                for (var i = 0; i < 20; i++) dw.Tick();
                D(dw);
                dw.Handle(new JsonObject { ["type"] = "command", ["name"] = "duty start 4" });
                var ent = D(dw);
                dw.Handle(new JsonObject { ["type"] = "ready" });
                dw.Handle(new JsonObject { ["type"]="sprint", ["seq"]=17 });
                dw.Handle(new JsonObject { ["type"]="sprint", ["seq"]=18 });
                Check(FieldWorlds.DetectionScale(21,15,18)==0.7 && FieldWorlds.DetectionScale(100,15,18)==0.7 &&
                    FieldWorlds.DetectionScale(15,15,18)==1 && FieldWorlds.DetectionScale(21,15,0)==0.4 &&
                    FieldWorlds.DetectionScale(25,15,0)==0, "CFC4 level sync caps detection gap without boosting lower levels or changing fields");
                var sprints=D(dw).Where(m=>(string?)m["type"]=="sprint-result").ToArray();
                Check(sprints.Length==2 && (bool?)sprints[0]["accepted"]==true &&
                    (bool?)sprints[1]["accepted"]==false && ((string?)sprints[1]["reason"])?.StartsWith("recast ")==true,
                    "CFC4 Sprint allowed after entry, immediate repeat on cooldown");
                var (inWorld, members, living, names) = dw.DutyWorldSummary();
                Check(dw.CheckPartyLevelsForTest(18), "CFC4 leader and all three allies actually synchronized to Lv18, rejecting stale runs and wrong jobs");
                var heldAtEntry = dw.DirectorHeldFor(4)?.Count ?? 0;
                var probe = Environment.GetEnvironmentVariable("OF_SASTASHA_PRESENCE") == "1";
                Check(inWorld && members == 4 && living + heldAtEntry >= 97 && heldAtEntry == (probe ? 21 : 17) && !ent.Any(m => (string?)m["type"] == "zone"),
                    $"E24/E25: duty start 4 -> the rules stand in the Sastasha instance map (1036) with a party of {members} (3 recruited), {living} living placements, {heldAtEntry} held for the director (director-4.json), no extra 'zone' message");
                // The isolated configuration allows linked reinforcements only in the active encounter.
                long[] linked = [3988322, 4087814, 4087815, 3988323, 3978761, 3978770, 4064937, 4064938];
                var batch = dw.DirectorHeldFor(4)!.Where(x => x != 4334189 && (!probe || !linked.Contains(x))).ToArray();
                if (probe)
                {
                    dw.Handle(new JsonObject { ["type"] = "duty-director", ["op"] = "guards", ["stage"] = 1, ["layouts"] = new JsonArray(3978761) });
                    Check(dw.DutyWorldSummary().Living == living && batch.Length == 12, "CFC4 guards rejected before an active wave");
                }
                dw.Handle(new JsonObject { ["type"] = "duty-director", ["op"] = "release", ["layouts"] = new JsonArray(batch.Select(x => JsonValue.Create(x)).ToArray<JsonNode?>()) });
                for (var i = 0; i < 5; i++) dw.Tick();
                var mobs = D(dw).Where(m => (string?)m["type"] == "duty-mob").ToList();
                var (_, _, living2, _) = dw.DutyWorldSummary();
                Check(living2 == living + batch.Length && mobs.All(m => (string?)m["ev"] != "dead"), $"E25: duty-director release spawns the {batch.Length} held placements (scene Madison 4334189 stays held) ({living} -> {living2} living); duty-mob events so far {mobs.Count}");
                var tc = new[] { "古殼蟹", "壞血野狗", "巨蚌", "影火", "沙斯塔夏歐羅彭", "洞穴海月水母", "海虎牙 鄧恩", "蛇尾海盜", "蛇爪海盜", "蛇眼海盜", "蛇鱗海盜", "鄧恩的護衛", "銳牙夸爾", "麥迪森船長", "黑蝙蝠" };
                Check(names.All(tc.Contains) && names.Contains("鄧恩的護衛") == !probe, "E24: every instance placement name is a TC BNpcName of encounters/1036.json: " + string.Join(",", names));
                // Give this host a clean synthetic client. Bare Tick() would
                // expire every player cast and test only the companions' DPS.
                due.Clear(); timeline.Clear(); stepTick=clientBusyUntil=fakeReportAt=0; seqN=100;
                walkTo=fakeFeet=null;
                var all=new List<JsonObject>();
                bool awarded=false;
                // Test harness only. Use real HP events and game ticks, without a client or a wall-clock timer.
                // exercise the director's internal commands with one sealed corner per surviving wave.
                var fightingAdds = new HashSet<long>();
                int liveWave = 0, calledGuards = 0;
                long resolveAt = long.MaxValue;
                bool calledDogs = false;
                void WaveRequest(int stage, params long[] sites)
                {
                    dw.Handle(new JsonObject { ["type"] = "duty-director", ["op"] = "guards", ["stage"] = stage,
                        ["layouts"] = new JsonArray(sites.Select(x => JsonValue.Create(x)).ToArray<JsonNode?>()) });
                }
                void ReplayEncounter(JsonObject m)
                {
                    long layout = (long)m["layout"]!;
                    var ev = (string?)m["ev"];
                    if (ev == "engaged" && linked.Contains(layout)) fightingAdds.Add(layout);
                    if (ev is "dead" or "reset" && layout == 3978771) resolveAt = long.MaxValue;
                    if (ev != "hp") return;
                    double hp = (double)m["pct"]!;
                    if (layout == 4035056 && hp <= 50 && !calledDogs)
                    {
                        calledDogs = true;
                        dw.Handle(new JsonObject { ["type"] = "duty-director", ["op"] = "release",
                            ["layouts"] = new JsonArray(linked.Take(4).Select(x => JsonValue.Create(x)).ToArray<JsonNode?>()) });
                    }
                    if (layout != 3978771) return;
                    int wave = hp switch { <= 40 => 3, <= 60 => 2, <= 80 => 1, _ => 0 };
                    if (wave <= liveWave) return;
                    liveWave = wave;
                    resolveAt = stepTick + 15 * CombatWorld.TicksPerSecond;
                    // The previous phase and a mixed group must not consume the pending wave.
                    WaveRequest(wave - 1, 4064938);
                    WaveRequest(wave, 3988322, 4064938);
                }
                void Collect(IEnumerable<JsonObject> messages)
                {
                    foreach (var m in messages)
                    {
                        var type=(string?)m["type"];
                        if (type is "spawn" or "duty-result") all.Add(m);
                        if (type=="duty-result" && (string?)m["action"]=="award") awarded=true;
                        if (probe && type=="duty-mob") ReplayEncounter(m);
                    }
                }
                for (var step=0; step<24 && dw.InDuty && !awarded; step++)
                {
                    if (!dw.DutyInCombat) dw.Handle(new JsonObject { ["type"]="command", ["name"]="duty next bosses" });
                    for (var i=0; i<60*CombatWorld.TicksPerSecond && !awarded; i++)
                    {
                        Collect(Step(dw));
                        if (probe && !awarded && stepTick >= resolveAt)
                        {
                            resolveAt = long.MaxValue;
                            WaveRequest(liveWave, linked.Skip(4).Take(liveWave).ToArray());
                            WaveRequest(liveWave, 4064938); // duplicate with an extra, sealed site
                            calledGuards++;
                        }
                        if (dw.PartyDown) break;
                    }
                    Collect(D(dw));
                }
                if (a.ClientTimed)
                {
                    int asked=timeline.Count(m=>m.Kind=="intent"), accepted=timeline.Count(m=>m.Kind=="confirmed");
                    Check(accepted>0 && asked>=accepted,$"CFC4 simulated cast acknowledgements {accepted}/{asked}");
                }
                if (probe)
                {
                    Check(calledDogs && linked.Take(4).All(fightingAdds.Contains), "CFC4 all four hounds joined from the director call");
                    Check(liveWave == 3 && calledGuards > 0 && linked.Skip(4).Take(3).All(fightingAdds.Contains) &&
                        !fightingAdds.Contains(4064938), "CFC4 three thresholds, unsealed guards joined once, sealed corner stayed hidden");
                    Check(!dw.DutyWorldSummary().Names.Contains("鄧恩的護衛"), "CFC4 no surviving guards on clear");
                }
                var downs = all.Where(m => (string?)m["type"] == "duty-result" && (string?)m["op"] == "event").Select(m => m.ToJsonString()).ToList();
                var clear = all.FirstOrDefault(m => (string?)m["type"] == "duty-result" && (string?)m["action"] == "award" && (string?)m["op"] == "event");
                Check(all.Any(m => (string?)m["type"] == "spawn" && (int?)m["bnpcName"] == 1206) && clear is not null && (long?)clear["exp"] == 23500 &&
                    all.Count(m=>(string?)m["type"]=="duty-result" && (string?)m["action"]=="award")==1,
                    "E24: the bosses were fought by the combat rules in the instance; 海虎牙 鄧恩 (1206) down -> clear award (exp 23500): " + string.Join(" | ", downs));
                dw.Handle(new JsonObject { ["type"] = "command", ["name"] = "duty leave" });
                var after = D(dw);
                var zone = after.FirstOrDefault(m => (string?)m["type"] == "zone");
                var (inW2, members2, _, _) = dw.DutyWorldSummary();
                Check(!dw.CheckPartyLevelsForTest(18), "CFC4 party levels are no longer available after leaving");
                Check(dw.CareerLevelForTest()>=levelBeforeDuty, "CFC4 exit preserved the permanent level");
                Check(zone is not null && (int)zone["territory"]! == (int)launch["territory"]! && !dw.InDuty && !inW2 && members2 <= 1,
                    $"E24: leave -> back at the launch territory, recruited members gone (party {members2}): " + zone?.ToJsonString());
                // Finish a different duty session before the old party's revival timer fires.
                // Fill the diagnostics ring first on re-entry to catch a count-based cursor.
                var oldRestart = Environment.GetEnvironmentVariable("OF_DUTY_WIPE_RESTART_S");
                try
                {
                    Environment.SetEnvironmentVariable("OF_DUTY_WIPE_RESTART_S", "2");
                    void Reenter()
                    {
                        dw.Handle(new JsonObject { ["type"] = "ready" });
                        dw.Handle(new JsonObject { ["type"] = "command", ["name"] = "duty start 4" });
                        dw.Handle(new JsonObject { ["type"] = "ready" });
                        dw.Tick();
                        D(dw);
                    }
                    static bool Restart(JsonObject r) => (string?)r["type"] == "warp" && (string?)r["reason"] == "duty wipe restart";
                    static bool Wipe(JsonObject r) => (string?)r["type"] == "duty-result" && (string?)r["op"] == "wipe" && (string?)r["action"] == "state";
                    Reenter();
                    Check(dw.DefeatDutyPartyForTest() && D(dw).Count(Wipe) == 1, "duty: one pending revival after an actual party defeat");
                    dw.Handle(new JsonObject { ["type"] = "command", ["name"] = "duty leave" });
                    D(dw);
                    dw.PrimeWipeHistoryForTest();
                    Reenter();
                    for (int i = 0; i < 2 * CombatWorld.TicksPerSecond + 4; i++) dw.Tick();
                    var fresh = D(dw);
                    Check(dw.InDutyWorld && !fresh.Any(Restart) && !fresh.Any(Wipe), "duty: old revival and wipe history have no effect on re-entry");
                    Check(dw.DefeatDutyPartyForTest() && D(dw).Count(Wipe) == 1, "duty: wipe beyond the 32-entry history still delivered");
                    dw.Handle(new JsonObject { ["type"] = "death-return" });
                    var early = D(dw);
                    Check(!early.Any(r => (string?)r["type"] == "warp") && early.Any(r =>
                        (string?)r["type"] == "death-return-result" && (string?)r["reason"] == "duty-restart-pending"),
                        "duty: manual return cannot duplicate a pending party revival");
                    for (int i = 0; i < 2 * CombatWorld.TicksPerSecond + 4; i++) dw.Tick();
                    var revived = D(dw);
                    Check(revived.Count(Restart) == 1 && !revived.Any(Wipe), "duty: one restart in the current instance");
                    dw.Handle(new JsonObject { ["type"] = "command", ["name"] = "duty leave" });
                    D(dw);
                }
                finally { Environment.SetEnvironmentVariable("OF_DUTY_WIPE_RESTART_S", oldRestart); }
            }
            catch (Exception ex) { Check(false, "E24 duty world self-test threw " + ex.GetType().Name + ": " + ex.Message + " " + ex.StackTrace?.Split((char)10).FirstOrDefault()); }
            finally { Environment.SetEnvironmentVariable("OF_DUTY", before); }
        }
        // E24 gear audit (work/lane-gear-audit/audit.md): race/gender restriction, CanHq, HQ vs set/special bonus split, stat caps, magic potency
        try
        {
            var ic = ItemCatalog.Load(Path.Combine(a.ProjectRoot, "data/original-client/items/items.json"));
            var femaleOnly = ic.Rows.Values.First(r => r.IsEquipment && r.Restrict == 3);
            Check(!ic.CanWear(femaleOnly, 1, 0) && ic.CanWear(femaleOnly, 1, 1) && ic.CanWear(ic.Find(2055)!, 1, 0),
                $"E24: EquipRestriction 3 ({femaleOnly.Id} {femaleOnly.Name}) refuses a male character, admits a female one; unrestricted 2055 admits anyone");
            Check(!ic.Find(2055)!.CanHq && !ic.Find(1995)!.CanHq && !ic.Find(1749)!.CanHq, "E24: starter weapons 2055/1995/1749 cannot be HQ (TC Item.CanBeHq)");
            var set1618 = ic.Find(1618)!;
            Check(set1618.SpecialKind == 2 && set1618.HqParams.Count == 0 && set1618.SpecialParams.Count > 0,
                "E24: 1618 牙兵利劍 BaseParamSpecial is a set bonus (ItemSpecialBonus 2), not an HQ bonus");
            var inv = new ClientInventory();
            var rulesI = new InventoryRules(ic);
            rulesI.Add(inv, 2055, 1, hq: true);
            var stack = inv.Containers.Values.SelectMany(c => c.Values).FirstOrDefault(st => st.ItemId == 2055);
            Check(stack is not null && !stack.Hq, "E24: a grant of 2055 as HQ is stored NQ (CanHq false)");
            var sp = PlayerStatPipeline.Load(a.ProjectRoot);
            if (sp is not null)
            {
                var cnj = sp.Compute("CNJ", 30, 1, []);
                var thm = sp.Compute("THM", 30, 1, []);
                Check(cnj.Values["AttackMagicPotency"] == cnj.Values["MND"] && thm.Values["AttackMagicPotency"] == thm.Values["INT"] && sp.HasCaps && sp.StatCap(30, 4, 4) > 0,
                    $"E24: attack magic potency = main stat (CNJ MND {cnj.Values["MND"]}, THM INT {thm.Values["INT"]}); stat caps loaded (ilvl 30 INT body cap {sp.StatCap(30, 4, 4)})");
            }
        }
        catch (Exception ex) { Check(false, "E24 gear audit self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        // E24 quest rules: generic class category gate (generalised 咒術士 rule) and the EObj / location objective op
        {
            var rew = new QuestRewardDef(0, 0, [], []);
            var steps = new List<QuestStepDef> { new(0, "accept", [1], []), new(1, "wait-at-location", [], []) { TargetEobjs = [2001426] }, new(255, "report", [1], []) };
            var gla = new QuestDef(65797, "test", 1, "劍術士", 0, [], "all", 1, 1, steps, rew);
            var qr = new QuestRules(new QuestCatalog([gla], new Dictionary<int, HashSet<int>>()));
            var log = new ClientQuestLog();
            Check(qr.AcceptBlock(log, gla, "THM", 10, 7) == "class" && qr.AcceptBlock(log, gla, "PLD", 30, 1) is null && qr.AcceptBlock(log, gla, "GLA", 10, 1) is null,
                "E24: class category 劍術士 admits GLA/PLD only (generalised from the 咒術士 rule)");
            qr.Accept(log, gla, 1);
            var wrong = qr.Interact(log, gla, 2000001); var right = qr.Interact(log, gla, 2001426);
            Check(!wrong.Ok && wrong.Reason == "wrong-eobj" && right.Ok && right.Entry!.Seq == 255, "E24: interact op advances a wait-at-location step only for its EObj target (2001426 指定地點)");
            // E24 IC-QGEN-1: a listed quest is reachable only with front-served capabilities and a reachable chain (interim skill lock uses this)
            var qa = new QuestDef(1, "a", 1, "所有職業", 0, [], "all", 1, 1, steps, rew);
            var qb = new QuestDef(2, "b", 1, "所有職業", 0, [1], "all", 1, 1, steps, rew) { Capabilities = ["quest-battle"] };
            var qc = new QuestDef(3, "c", 1, "所有職業", 0, [2], "all", 1, 1, steps, rew);
            var qd = new QuestDef(4, "d", 1, "所有職業", 0, [1], "all", 1, 1, steps, rew) { Capabilities = ["hand-over"] };
            var cat = new QuestCatalog([qa, qb, qc, qd], new Dictionary<int, HashSet<int>>());
            Check(cat.Reachable(1) && !cat.Reachable(2) && !cat.Reachable(3) && cat.Reachable(4) && !cat.Reachable(99),
                "E24: QuestCatalog.Reachable = listed + front-served capabilities + reachable chain (quest-battle holds 2 and its follower 3)");
            var live = QuestCatalog.Load(Path.Combine(a.ProjectRoot, "data", "original-client", "quests", "playable.json"));
            CheckBetrayal(a.ProjectRoot,Path.Combine(dir,"qb29"),Check);
            Check(new[] { "accept", "emote", "talk", "interact", "hand-over", "complete" }.All(name =>
                    QuestHost.OutsideRescueZone(true, 66002, name, null) &&
                    QuestHost.OutsideRescueZone(true, 66002, name, () => 128) &&
                    !QuestHost.OutsideRescueZone(true, 66002, name, () => 134) &&
                    !QuestHost.OutsideRescueZone(false, 66002, name, () => 128) &&
                    !QuestHost.OutsideRescueZone(true, 66003, name, () => 128)) &&
                !QuestHost.OutsideRescueZone(true, 66002, "abandon", () => 128),
                "66002 trial only: require authoritative territory 134 for rescue progress, never for abandonment");
            if (live.Find(66633) is { } q66633)
                Check(!live.Reachable(66633) && q66633.Capabilities.Contains("quest-battle"),
                    "E24: gate quest 66633 is listed in the general playable.json but not reachable (quest-battle), so the interim lock still treats it as not playable");
        }
        // E19 world tasks 2/5: a rules unlock-mount names the unlocked row (front: ACS 903 {Order, 1, row}); the next travel-state lists its Order
        // (front: PlayerSetup 0x2cc bit); flight data is attached by default (OF_FLIGHT unset), so flight-sync answers without an error.
        {
            List<JsonObject> D(Bridge bb) => bb.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            try
            {
                using var wb = new Bridge(a with { StateDir = Path.Combine(dir, "e19world"), TestCareerLevel = 0 });
                wb.Load(); wb.Handle(new JsonObject { ["type"] = "hello" }); D(wb);
                wb.Handle(new JsonObject { ["type"] = "command", ["name"] = "travel unlock-mount 1" });
                var um = D(wb).FirstOrDefault(m => (string?)m["type"] == "travel-result" && (string?)m["op"] == "unlock-mount");
                Check(um is not null && (bool)um["accepted"]! && (int)um["unlockedMount"]! == 1 && (int)um["order"]! >= 0,
                    "E19: unlock-mount result carries unlockedMount 1 and its Mount.Order: " + um?.ToJsonString());
                wb.Handle(new JsonObject { ["type"] = "travel-sync", ["requestId"] = 37 });
                var ts = D(wb).FirstOrDefault(m => (string?)m["type"] == "travel-state");
                Check((int?)ts?["requestId"] == 37, "Travel login reply retains the request ID through the host");
                Check(ts is not null && um is not null && ts["mountOrders"]!.AsArray().Any(o => (int)o! == (int)um["order"]!),
                    "E19: travel-state mountOrders lists the unlocked Order (login PlayerSetup 0x2cc): " + ts?["mountOrders"]?.ToJsonString());
                wb.Handle(new JsonObject { ["type"] = "flight-sync" });
                var fs = D(wb).FirstOrDefault(m => (string?)m["type"] == "flight-state");
                Check(fs is not null && fs["error"] is null || Environment.GetEnvironmentVariable("OF_FLIGHT") == "0",
                    "E19: flight data attached by default (flight-sync answered without error): " + fs?.ToJsonString());
            }
            catch (Exception ex) { Check(false, "E19 world self-test threw " + ex.GetType().Name + ": " + ex.Message); }
        }
        // E26-opening (switch OF_OPENING, default off; engineering check only, never run in the client): off = a select is what it was (the opening
        // territory named by a front is ignored, 182 is not served); on = a NEW career starts in its opening territory at the data start point and
        // returns there on relog, an existing career keeps today's rule, every way out is refused, the first quest stays, accepting the quest whose
        // receiver is in the city moves the character there (quest-result first, then one `zone`); off again = a career saved in 182 enters 130.
        {
            List<JsonObject> D(Bridge bb) => bb.Drain().Select(l => JsonNode.Parse(l)!.AsObject()).ToList();
            var openingBefore = Environment.GetEnvironmentVariable(OpeningData.Switch);
            double[] home = [-144.305, -3.155, -163.06];       // charamake-tc.json towns[3].homeAetheryte.position (what the front sends as startPos)
            JsonObject Sel(string id, string job, int? opening)
            {
                var o = new JsonObject { ["type"] = "select", ["careerId"] = id, ["name"] = "Opening " + job, ["job"] = job, ["classJob"] = 0, ["startTerritory"] = 130,
                    ["startPos"] = new JsonArray(home[0], home[1], home[2]), ["weaponItem"] = 0 };
                if (opening is { } ot) o["openingTerritory"] = ot;
                return o;
            }
            JsonObject? Entered(Bridge bb, JsonObject select) { bb.Handle(select); return D(bb).LastOrDefault(m => (string?)m["type"] is "entered" or "select-failed"); }
            bool At(JsonObject? m, int territory, double x, double y, double z) => m is not null && (string?)m["type"] == "entered" && (int)m["territory"]! == territory &&
                Math.Abs((double)m["x"]! - x) < 0.01 && Math.Abs((double)m["y"]! - y) < 0.01 && Math.Abs((double)m["z"]! - z) < 0.01;
            try
            {
                var towns = OpeningData.Load(a.ProjectRoot);
                var uldah = towns.FirstOrDefault(t => t.City == "uldah");
                Check(towns.Count == 3 && uldah is { OpeningTerritory: 182, CityTerritory: 130 } && towns.Any(t => t is { City: "gridania", OpeningTerritory: 183, CityTerritory: 132 }) &&
                    towns.Any(t => t is { City: "limsa", OpeningTerritory: 181, CityTerritory: 128 }),
                    "E26-opening data: 182->130 uldah, 183->132 gridania, 181->128 limsa (" + OpeningData.RelativePath + ")");
                if (uldah is null) throw new InvalidOperationException("no uldah row in " + OpeningData.RelativePath);
                var openingDir = Path.Combine(dir, "opening");
                Environment.SetEnvironmentVariable(OpeningData.Switch, null);
                using (var off = new Bridge(a with { StateDir = Path.Combine(dir, "opening-off"), TestCareerLevel = 0 }))
                {
                    off.Load(); off.Handle(new JsonObject { ["type"] = "hello" }); D(off);
                    var e0 = Entered(off, Sel("oc-open-off", "THM", 182));
                    Check(At(e0, 130, home[0], home[1], home[2]), "E26-opening off: a new career enters 130 at the home aetheryte point even when a front names 182: " + e0?.ToJsonString());
                    off.Handle(new JsonObject { ["type"] = "command", ["name"] = "travel to 182" });
                    var t0 = D(off);
                    Check(!t0.Any(m => (string?)m["type"] == "zone") && t0.Any(m => (string?)m["type"] == "log" && ((string?)m["text"] ?? "").Contains("182: not served")),
                        "E26-opening off: territory 182 is not served (no opening map registered)");
                }
                Environment.SetEnvironmentVariable(OpeningData.Switch, "1");
                var lines = TravelCatalog.Load(Path.Combine(a.ProjectRoot, "data/original-client/travel")).ZoneLines;
                var trap = lines.FirstOrDefault(l => l.Candidates.Contains(182) && l.DestPos is not null);
                using (var ob = new Bridge(a with { StateDir = openingDir, TestCareerLevel = 0 }))
                {
                    ob.Load(); ob.Handle(new JsonObject { ["type"] = "hello" }); D(ob);
                    var e1 = Entered(ob, Sel("oc-existing", "GLA", null));
                    Check(At(e1, 130, home[0], home[1], home[2]), "E26-opening on: a select without the opening key (front switch off) keeps today's start in 130: " + e1?.ToJsonString());
                    var e2 = Entered(ob, Sel("oc-new", "THM", 182));
                    Check(At(e2, 182, uldah.X, uldah.Y, uldah.Z) && Math.Abs((double)e2!["rot"]! - uldah.Facing) < 0.001,
                        $"E26-opening on: a NEW career starts in 182 at the data start point ({uldah.X},{uldah.Y},{uldah.Z}): " + e2?.ToJsonString());
                    var e3 = Entered(ob, Sel("oc-existing", "GLA", 182));
                    Check(At(e3, 130, home[0], home[1], home[2]), "E26-opening on: an EXISTING career without a saved location is untouched (130) even when the front names 182: " + e3?.ToJsonString());
                    var e4 = Entered(ob, Sel("oc-new", "THM", 182));
                    Check(At(e4, 182, uldah.X, uldah.Y, uldah.Z), "E26-opening on: relog of the new career returns to the saved opening location: " + e4?.ToJsonString());
                    var e5 = Entered(ob, Sel("oc-wrong-city", "THM", 183));
                    Check(At(e5, 130, home[0], home[1], home[2]), "E26-opening on: an opening territory of another city is refused for a new career (normal start): " + e5?.ToJsonString());
                    Entered(ob, Sel("oc-new", "THM", 182));
                    ob.Handle(new JsonObject { ["type"] = "travel-sync" });
                    var ts = D(ob).FirstOrDefault(m => (string?)m["type"] == "travel-state");
                    Check(ts is not null && ts["error"] is null && (int)ts["territory"]! == 182, "E26-opening on: travel-sync in 182 answers without error: " + ts?.ToJsonString());
                    // every way out is refused with a result and a log line; nothing moves
                    var refusedAll = true; var moved = false; var said = 0;
                    var outs = new List<JsonObject>
                    {
                        new() { ["type"] = "travel-op", ["ctx"] = 1L, ["op"] = "zone-line", ["exitId"] = trap?.ExitId ?? 0L },
                        new() { ["type"] = "teleport", ["aetheryte"] = 9, ["ticket"] = false },
                        new() { ["type"] = "travel-op", ["ctx"] = 2L, ["op"] = "teleport-commit" },
                        new() { ["type"] = "travel-op", ["ctx"] = 3L, ["op"] = "return", ["commit"] = false },
                        new() { ["type"] = "travel-op", ["ctx"] = 4L, ["op"] = "return", ["commit"] = true },
                        new() { ["type"] = "travel-op", ["ctx"] = 5L, ["op"] = "aethernet", ["from"] = 9, ["to"] = 33 },
                        new() { ["type"] = "zonejump", ["exitId"] = trap?.ExitId ?? 0L },
                    };
                    foreach (var req in outs)
                    {
                        ob.Handle(req);
                        var got = D(ob);
                        refusedAll &= got.Any(m => (string?)m["type"] == "travel-result" && m["accepted"]!.GetValue<bool>() == false && (string?)m["reason"] == TravelHost.OpeningRefusal);
                        moved |= got.Any(m => (string?)m["type"] is "zone" or "travel-failed");
                        said += got.Count(m => (string?)m["type"] == "log" && ((string?)m["text"] ?? "").Contains("refused in the opening territory 182"));
                    }
                    for (var i = 0; i < 30; i++) ob.Tick();
                    moved |= D(ob).Any(m => (string?)m["type"] == "zone");
                    Check(trap is not null && refusedAll && !moved && said == outs.Count,
                        $"E26-opening on: zone line {trap?.ExitId} (-> {trap?.Dest}), teleport, Return, aethernet and a client 527 are refused in 182 ({TravelHost.OpeningRefusal}), each with a log line; no zone change (said {said}/{outs.Count})");
                    // quests: the first quest stays in the opening; accepting the quest whose receiver is in the city moves there
                    var live = QuestCatalog.Load(Path.Combine(a.ProjectRoot, "data", "original-client", "quests", "playable.json"));
                    var cities = new Dictionary<int, int> { [182] = 130, [183] = 132, [181] = 128 };
                    var first = live.Quests.Values.Single(q => q.IssuerTerritory == 182 && q.ReceiverTerritory == 182 && q.Previous.Count == 0);
                    var second = live.Quests.Values.Single(q => OpeningRules.ExitCity(q, 182, cities) == 130 && q.StartClassJobId == 7);
                    JsonObject QOp(long ctx, string op, int quest, int npc) => new() { ["type"] = "quest-op", ["ctx"] = ctx, ["op"] = op, ["questId"] = quest, ["npc"] = npc, ["choice"] = 0 };
                    ob.Handle(QOp(11, "accept", first.Id, first.IssuerNpc));
                    var a1 = D(ob);
                    ob.Handle(QOp(12, "complete", first.Id, first.ReceiverNpc));
                    var c1 = D(ob);
                    bool Ok(List<JsonObject> ms, string op) => ms.Any(m => (string?)m["type"] == "quest-result" && (string?)m["op"] == op && m["accepted"]!.GetValue<bool>());
                    Check(Ok(a1, "accept") && Ok(c1, "complete") && !a1.Concat(c1).Any(m => (string?)m["type"] == "zone"),
                        $"E26-opening on: first quest {first.Id} {first.Name} is accepted and completed inside 182 with no zone change: " +
                        string.Join(" ", a1.Concat(c1).Where(m => (string?)m["type"] == "quest-result").Select(m => $"{m["op"]}:{m["accepted"]}:{m["reason"]}")));
                    ob.Handle(new JsonObject { ["type"] = "pos", ["x"] = 21.5, ["y"] = 7.45, ["z"] = -80.0, ["rot"] = 0.5 });    // the player walked to 莫莫蒂
                    D(ob);
                    ob.Handle(QOp(13, "accept", second.Id, second.IssuerNpc));
                    var a2 = D(ob);
                    var iResult = a2.FindIndex(m => (string?)m["type"] == "quest-result" && m["accepted"]!.GetValue<bool>());
                    var zones = a2.Select((m, i) => (m, i)).Where(x => (string?)x.m["type"] == "zone").ToList();
                    Check(iResult >= 0 && zones.Count == 1 && zones[0].i > iResult && (int)zones[0].m["territory"]! == 130 &&
                        Math.Abs((double)zones[0].m["x"]! - 21.5) < 0.01 && Math.Abs((double)zones[0].m["y"]! - 7.45) < 0.01 && Math.Abs((double)zones[0].m["z"]! - -80.0) < 0.01,
                        $"E26-opening on: accepting {second.Id} {second.Name} (issuer @{second.IssuerTerritory}, receiver @{second.ReceiverTerritory}) sends the quest-result, then exactly one zone to 130 at the same point: " +
                        string.Join(" ", a2.Where(m => (string?)m["type"] is "quest-result" or "zone" or "log").Select(m => m.ToJsonString())));
                    ob.Handle(new JsonObject { ["type"] = "quest-sync" });
                    var qs = D(ob).FirstOrDefault(m => (string?)m["type"] == "quest-state");
                    Check(qs is not null && qs["active"]!.AsArray().Any(e => (int)e!["quest"]! == second.Id && (int)e["seq"]! == 1) && qs["completed"]!.AsArray().Any(c => (int)c! == first.Id),
                        $"E26-opening on: after the move {second.Id} is still active at seq 1 and {first.Id} is completed");
                    ob.Handle(new JsonObject { ["type"] = "teleport", ["aetheryte"] = 9, ["ticket"] = false });
                    var tq = D(ob).FirstOrDefault(m => (string?)m["type"] == "travel-result");
                    Check(tq is not null && (string?)tq["reason"] != TravelHost.OpeningRefusal, "E26-opening on: in the city (130) travel is no longer refused as opening: " + tq?.ToJsonString());
                    var e6 = Entered(ob, Sel("oc-new", "THM", 182));
                    Check(At(e6, 130, 21.5, 7.45, -80.0), "E26-opening on: relog after the move enters 130 at the saved point: " + e6?.ToJsonString());
                    var e7 = Entered(ob, Sel("oc-roll", "PGL", 182));
                    Check(At(e7, 182, uldah.X, uldah.Y, uldah.Z), "E26-opening on: a second new career (PGL) also starts in 182: " + e7?.ToJsonString());
                }
                Environment.SetEnvironmentVariable(OpeningData.Switch, null);
                using (var back = new Bridge(a with { StateDir = openingDir, TestCareerLevel = 0 }))
                {
                    back.Load(); back.Handle(new JsonObject { ["type"] = "hello" }); D(back);
                    var r1 = Entered(back, Sel("oc-roll", "PGL", null));
                    Check(At(r1, 130, uldah.X, uldah.Y, uldah.Z) && Math.Abs((double)r1!["rot"]! - uldah.Facing) < 0.001,
                        "E26-opening rollback (switch off again): a career saved in 182 enters the city 130 at the same point and facing: " + r1?.ToJsonString());
                    var r1b = Entered(back, Sel("oc-roll", "PGL", null));
                    Check(At(r1b, 130, uldah.X, uldah.Y, uldah.Z), "E26-opening rollback: a second switch-off login is the same (the save was not rewritten to 130's first PopRange or anything else): " + r1b?.ToJsonString());
                    var r2 = Entered(back, Sel("oc-new", "THM", null));
                    Check(At(r2, 130, 21.5, 7.45, -80.0), "E26-opening rollback: the career that already moved to 130 is unchanged: " + r2?.ToJsonString());
                    var r3 = Entered(back, Sel("oc-existing", "GLA", null));
                    Check(r3 is not null && (string?)r3["type"] == "entered" && (int)r3["territory"]! == 130, "E26-opening rollback: the career that never had a saved location still enters 130: " + r3?.ToJsonString());
                }
                // the rollback is session-only: the save still says 182, so switching on again returns the career to the opening territory,
                // where the first quest's receiver and the next quest's issuer stand (an accepted first quest is not stranded)
                Environment.SetEnvironmentVariable(OpeningData.Switch, "1");
                var live2 = QuestCatalog.Load(Path.Combine(a.ProjectRoot, "data", "original-client", "quests", "playable.json"));
                var first2 = live2.Quests.Values.Single(q => q.IssuerTerritory == 182 && q.ReceiverTerritory == 182 && q.Previous.Count == 0);
                bool Ok2(List<JsonObject> ms, string op) => ms.Any(m => (string?)m["type"] == "quest-result" && (string?)m["op"] == op && m["accepted"]!.GetValue<bool>());
                List<JsonObject> ga, gc; JsonObject? g2;
                using (var again = new Bridge(a with { StateDir = openingDir, TestCareerLevel = 0 }))
                {
                    again.Load(); again.Handle(new JsonObject { ["type"] = "hello" }); D(again);
                    var g1 = Entered(again, Sel("oc-roll", "PGL", 182));
                    Check(At(g1, 182, uldah.X, uldah.Y, uldah.Z), "E26-opening rollback is session-only: after a switch-off login the career saved in 182 re-enters 182 when the switch is on again: " + g1?.ToJsonString());
                    again.Handle(new JsonObject { ["type"] = "quest-op", ["ctx"] = 21L, ["op"] = "accept", ["questId"] = first2.Id, ["npc"] = first2.IssuerNpc, ["choice"] = 0 });
                    ga = D(again);
                }
                Environment.SetEnvironmentVariable(OpeningData.Switch, null);
                using (var mid = new Bridge(a with { StateDir = openingDir, TestCareerLevel = 0 }))
                {
                    mid.Load(); mid.Handle(new JsonObject { ["type"] = "hello" }); D(mid);
                    var m1 = Entered(mid, Sel("oc-roll", "PGL", null));
                    Check(At(m1, 130, uldah.X, uldah.Y, uldah.Z), "E26-opening rollback with the first quest active: the switch-off login enters 130 for the session: " + m1?.ToJsonString());
                }
                Environment.SetEnvironmentVariable(OpeningData.Switch, "1");
                using (var again2 = new Bridge(a with { StateDir = openingDir, TestCareerLevel = 0 }))
                {
                    again2.Load(); again2.Handle(new JsonObject { ["type"] = "hello" }); D(again2);
                    g2 = Entered(again2, Sel("oc-roll", "PGL", 182));
                    again2.Handle(new JsonObject { ["type"] = "quest-op", ["ctx"] = 22L, ["op"] = "complete", ["questId"] = first2.Id, ["npc"] = first2.ReceiverNpc, ["choice"] = 0 });
                    gc = D(again2);
                }
                Check(Ok2(ga, "accept") && At(g2, 182, uldah.X, uldah.Y, uldah.Z) && Ok2(gc, "complete"),
                    $"E26-opening rollback does not strand an accepted first quest: {first2.Id} accepted in 182, a switch-off login in between, then back in 182 it is completed at its receiver: " +
                    string.Join(" ", ga.Concat(gc).Where(m => (string?)m["type"] == "quest-result").Select(m => $"{m["op"]}:{m["accepted"]}:{m["reason"]}")) + " " + g2?.ToJsonString());
            }
            catch (Exception ex) { Check(false, "E26-opening self-test threw " + ex.GetType().Name + ": " + ex.Message); }
            finally { Environment.SetEnvironmentVariable(OpeningData.Switch, openingBefore); }
        }
        IntroSelfTest.Run(a, dir, Check);   // E26-intro (IntroSelfTest.cs): sets and restores its own switches
        OpeningExitChecks.Run(a, dir, Check);   // E26-cutflags (OpeningExitChecks.cs): sets and restores its own switches
        Environment.SetEnvironmentVariable(IntroTourTable.Switch, introShell);
        Environment.SetEnvironmentVariable(OpeningExitData.Switch, exitShell);
        RangeRoomChecks.Run(a, dir, Check);   // E26-ranges (RangeRoomChecks.cs): sets and restores its own switches
        var wardCatalog=TerritoryCatalog.Load(a.ProjectRoot);
        Check(!wardCatalog.Maps.ContainsKey(339),"Mist not registered in default catalog");
        Check(wardCatalog.RegisterMistFerry() && wardCatalog.RegisterMistFerry() &&
            wardCatalog.Maps.TryGetValue(339,out var mistMap) && mistMap.Pops.ContainsKey(4664433) &&
            mistMap.Pops.ContainsKey(4323020) && mistMap.Pops.Count==2 && mistMap.Exits.Count==2 &&
            mistMap.Exits.All(e=>e.DestinationTerritoryId==135 && e.DestinationPopId==4374794) &&
            E27.HousingHost.Served(wardCatalog)(339,mistMap.Pops[4664433].Position),
            "Mist real ferry, independent foot entrance and two grounded returns to 135");
        EstateChecks.Run(a.ProjectRoot, dir, Check);
        E27.HousingChecks.Run(Check);   // E27 wire-housing (E27/HousingHost.cs): sets and restores OF_HOUSING itself
        DutyOpeningChecks.Run(a, dir, Check);   // E26-duty (DutyOpeningChecks.cs): sets and restores its own switches
        var teleportFailures = E27.TeleportWire.SelfCheck(TravelCatalog.Load(Path.Combine(a.ProjectRoot, "data/original-client/travel")));
        Check(teleportFailures.Count == 0, "E27 teleport checks " + string.Join("; ", teleportFailures));
        E27ShopsChecks.Run(a.ProjectRoot, Check);   // E27 wire-shops (E27/E27ShopsChecks.cs): sets and restores its own switch
        TrialMoveChecks.Run(a, dir, Check);   // E26-fix (TrialMoveChecks.cs): sets and restores its own switches
        E27.GatheringWireChecks.Run(a.ProjectRoot, dir, Check);   // E27 wire-gathering (own save, switches passed in, never from the shell)
        E27.CraftingWireChecks.Run(Check);   // E27 wire-crafting (E27/CraftingWireChecks.cs): stub port, reads no switch
        SaucerServiceChecks.Run(a.ProjectRoot, dir, Check);
        GoldSaucerChecks.Run(a.ProjectRoot, Check);   // E27 wire-gold-saucer (E27/GoldSaucerHost.cs): replays work/original-client-run/e27_gold_saucer_replay.json; sets and restores OF_SAUCER
        E27MountsMinionsChecks.Run(a.ProjectRoot, dir, Check);   // E27 wire-mounts-minions: sets and restores its own switch
        E27.RepairMateriaTransactionChecks.Run(a.ProjectRoot, dir, Check);
        { var e27rf = E27.RepairMateriaChecks.Run(); Check(e27rf.Count == 0, "E27 repair-materia checks " + (e27rf.Count == 0 ? "OK" : string.Join("; ", e27rf))); }   // E27 wire-repair-materia (E27/RepairMateriaChecks.cs, in-memory writer only)
        TreasureHuntChecks.Run(a.ProjectRoot, Check);   // E27 c5-sys-treasure-hunt (E27/TreasureHuntHost.cs): replays work/original-client-run/e27_treasure_hunt_replay.json; sets and restores OF_TREASURE_HUNT
        E27.BeastTribeChecks.Run(a.ProjectRoot, Check);   // E27 c5-sys-beast-tribes (E27/BeastTribeHost.cs): replays e27_beast_tribes_replay.json; sets and restores OF_TRIBE
        Environment.SetEnvironmentVariable(QuestRangeTable.Switch, rangeShell);
        Environment.SetEnvironmentVariable(RoomWarpHost.Switch, roomShell);
        try { Directory.Delete(dir, true); } catch (IOException) { }
        Console.WriteLine($"SELFTEST {checks - fails}/{checks}");
        return fails == 0 ? 0 : 1;
    }
}
