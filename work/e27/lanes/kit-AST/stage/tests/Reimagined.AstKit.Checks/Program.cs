// E28 lane kit-AST checks (work/e27/lanes/kit-AST). Engineering check only: nothing here is client or human-play evidence.
//
// Drives the automatic casting of 占星術師 on the path the original-client rules host uses (tools/suite/tests/route_rotation):
//   * kit:   JobData.LoadManifest(data/jobs) (needs the HOOKS.md lines), RunService { OriginalKitRuns = true } with the host quest data,
//            CNJ character -> Lv30, flag jobquest.67548, UnlockJob/SelectJob AST, AST experience to the level, EnterFieldRun(ast.foundation);
//   * rules: new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true), AutoAttacks on, LimitBreakArea off;
//   * actor: AutoCast; client-timed with every intent confirmed at once (the player), or rules-timed (an AI companion: same rules).
// Quest variants: "interim" = host default (an unplayable gate quest counts as done), "quests" = interim off + every gate quest flag,
// "noquest" = interim off and no gate quest (the quest-locked actions must stay unowned and unused).
// Assertions (facts from the local sheet export data/jobs/generated/ast/actions.json and the e28 kit table, never invented):
//   K1 the owned set equals the kit table row for the level (quests/interim), or that row minus the quest-locked actions (noquest);
//   K2 every used action is owned, unlocks at or below the level, and its gate quest is done or interim-satisfied;
//   K3 MP at the confirm >= the action's cost; MP and HP in [0, max]; every kit gauge in [0, max] on every tick;
//   K4 consecutive GCDs >= 150 ticks - 1 (TC recast 2.5 s); for every TC cooldown group the use C charges earlier is >= the level's recast - 1 tick
//      (C = the level's charges; recast after traits 189 / 644 from the kit table); 大宇宙 also obeys its own 180 s group;
//   K5 no confirm refused, no cast cancelled;
//   K6 gauges: 星極抽卡 only with 靈極抽卡 gauge 0, then 太陽神之衡/放浪神之箭/建築神之塔 (+王冠之領主 from 70) at 1, the 靈極 set at 0 and 靈極抽卡 at 1;
//      靈極抽卡 the mirror; draws alternate; each draw restores >= 20% of maximum MP (or to the maximum); a card is played only with its gauge
//      at 1 and leaves it at 0; 神諭 only with 神諭預備 (占卜 at Lv92+), which it consumes;
//   K7 光速: a 1.5 s spell confirmed while 光速 is active resolves at once, and without 光速 / 即刻詠唱 it starts a cast;
//   K8 every off-GCD damage action used is in the spec bracket of the level; a GCD outside it is counted as INFO;
//   K9 resource identity in a 130 s single-target fight: a draw in the first 15 s and a played card (Lv30+), 占卜 (50+), 王冠之領主 (70+),
//      神諭 (92+), the DoT family kept up (at least one use, at most one per 27 s);
//   K10 the same scenario twice gives the same action sequence (bracket levels);
//   K11 "dmg" scene (the dummy hits the AST for 30% HP every 4 s): no death, heals used (all legality checks above apply to them),
//      太陽星座 at 100 only with 太陽星座預備 (K6), 中間學派 at 100 grants it;
//   K12 opener shape (web-informed S3): first GCD from the 燒灼 family, first 占卜 5-12 s after the first GCD, 神諭 within 3 s after 占卜.
// Usage: Reimagined.AstKit.Checks <project-root> [<result.json>]
using System.Text.Json;
using Reimagined.Combat;
using Reimagined.Runs;

var project = args.Length > 0 ? Path.GetFullPath(args[0]) : FindUp(AppContext.BaseDirectory);
var resultPath = args.Length > 1 ? args[1] : null;
var jobsDir = Path.Combine(project, "data/jobs");
SkillCatalog catalog;
try { catalog = JobData.LoadManifest(jobsDir); }
catch (Exception e) { Console.WriteLine("FAIL load: " + e.Message.Split('\n').Take(8).Aggregate((a, b) => a + " | " + b)); return 2; }
if (!catalog.Jobs.Any(j => j.Id == "AST") || !catalog.Kits.ContainsKey("AST"))
{
    Console.WriteLine("FAIL AST is not in the catalog: apply work/e27/lanes/kit-AST/HOOKS.md (manifest entry + JobData.Apply lines)");
    return 2;
}
var quests = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), Path.Combine(project, "data/original-client/items/items.json"));
var sheet = GeneratedJob.Read(Path.Combine(jobsDir, "generated/ast/actions.json"));
using var tableDoc = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(jobsDir, "e28-kits/AST/kit-table.json")));
var ownedByLevel = new Dictionary<int, HashSet<string>>();
foreach (var row in tableDoc.RootElement.GetProperty("levels").EnumerateArray())
    ownedByLevel[row.GetProperty("level").GetInt32()] = row.GetProperty("owned").EnumerateArray().Select(x => x.GetString()!).ToHashSet(StringComparer.Ordinal);
var tableActions = tableDoc.RootElement.GetProperty("actions");
static double AtLevel(JsonElement row, string key, int level, double fallback)
{
    if (!row.TryGetProperty(key, out var t)) return fallback;
    var v = fallback;
    foreach (var p in t.EnumerateObject().OrderBy(p => int.Parse(p.Name)))
        if (int.Parse(p.Name) <= level) v = p.Value.GetDouble();
    return v;
}
(double Recast, int Charges) Timing(int actionId, int level, double sheetRecast, int sheetCharges)
{
    if (!tableActions.TryGetProperty(actionId.ToString(), out var row)) return (sheetRecast, Math.Max(1, sheetCharges));
    return (AtLevel(row, "recastByLevel", level, sheetRecast), Math.Max(1, (int)AtLevel(row, "chargesByLevel", level, sheetCharges)));
}
var spec = catalog.Kits["AST"].Spec ?? throw new InvalidOperationException("no AST spec rotation");
var astAbilities = catalog.Abilities.Where(a => a.JobIds.Contains("AST")).ToList();
var gauges = catalog.Kits["AST"].Resources.Select(r => r.Id).ToArray();
string[] astralSet = ["balance", "arrow", "spire", "lord"], umbralSet = ["spear", "bole", "ewer", "lady"];
var cardGauge = astAbilities.Where(a => a.Gameplay.TryGetProperty("gaugeCost", out _) && !a.Id.EndsWith("_draw", StringComparison.Ordinal))
    .ToDictionary(a => a.Id, a => a.Gameplay.GetProperty("gaugeCost").EnumerateObject().First().Name);
const int T = CombatWorld.TicksPerSecond;

var levels = (Environment.GetEnvironmentVariable("AST_LEVELS") ?? "30,34,40,45,46,50,54,58,60,62,64,68,70,72,74,76,78,80,82,85,86,88,90,92,94,96,98,100")
    .Split(',', StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
var cases = new List<(int Level, string Scene, string Timing, string Quests, int Seconds)>();
foreach (var l in levels)
{
    cases.Add((l, "st", "client", "interim", 130));
    cases.Add((l, "aoe", "client", "interim", 60));
    cases.Add((l, "st", "ai", "quests", 90));
    if (l is 45 or 54 or 60 or 64 or 100) cases.Add((l, "st", "client", "noquest", 60));
    if (l is 30 or 60 or 78 or 88 or 98 or 100) cases.Add((l, "dmg", "client", "interim", 90));
}
int[] twiceAt = [30, 50, 60, 70, 80, 90, 100];
var tmp = Path.Combine(Path.GetTempPath(), "ast-kit-checks-" + Guid.NewGuid().ToString("N")[..8]);
Directory.CreateDirectory(tmp);
var results = new List<Result>();
var failed = 0;
try
{
    foreach (var c in cases)
    {
        Result r;
        try
        {
            r = Run(c.Level, c.Scene, c.Timing, c.Quests, c.Seconds, "a");
            if (c.Scene == "st" && c.Timing == "client" && c.Quests == "interim" && twiceAt.Contains(c.Level))
            {
                var again = Run(c.Level, c.Scene, c.Timing, c.Quests, c.Seconds, "b");
                if (!r.Uses.SequenceEqual(again.Uses)) r.Bad($"K10 not deterministic: {r.Uses.Count} vs {again.Uses.Count} uses");
            }
        }
        catch (Exception e) { r = new Result { Name = $"L{c.Level} {c.Scene} {c.Timing} {c.Quests}" }; r.Bad("exception " + e.GetType().Name + ": " + e.Message.Split('\n')[0]); }
        results.Add(r);
        var head = $"{r.Name}: owned {r.Owned}, uses {r.Uses.Count} (gcd {r.Gcds}, ogcd {r.Ogcds}), instant-in-LS {r.LightspeedInstant}, first {string.Join(" ", r.Uses.Take(8).Select(u => u.Split('@')[0].Replace("ast.", "")))}";
        if (r.Fail.Count == 0) Console.WriteLine("PASS " + head);
        else { failed++; Console.WriteLine("FAIL " + head); foreach (var f in r.Fail.Take(8)) Console.WriteLine("     " + f); }
        foreach (var i in r.Info.Take(3)) Console.WriteLine("     INFO " + i);
    }
}
finally { try { Directory.Delete(tmp, true); } catch (IOException) { } catch (UnauthorizedAccessException) { } }
Console.WriteLine($"AST KIT {cases.Count - failed}/{cases.Count}");
if (resultPath is not null)
    File.WriteAllText(resultPath, JsonSerializer.Serialize(new { passed = cases.Count - failed, failed, cases = results.Select(r => new { r.Name, r.Owned, r.Gcds, r.Ogcds, r.LightspeedInstant, uses = r.Uses, fail = r.Fail, info = r.Info }) },
        new JsonSerializerOptions { WriteIndented = true }));
return failed == 0 ? 0 : 1;

Result Run(int level, string scene, string timing, string questMode, int seconds, string tag)
{
    var r = new Result { Name = $"L{level} {scene} {timing} {questMode}" };
    var dir = Path.Combine(tmp, $"{level}-{scene}-{timing}-{questMode}-{tag}");
    Directory.CreateDirectory(dir);
    var n = 0;
    const string owner = "ast-owner", id = "ast-kit";
    Operation Op(string what) => new(what + "-" + ++n, owner, id);
    using var runs = new RunService(catalog, Path.Combine(dir, "careers.json"), CombatCapabilities.Supports, saveMode: SaveMode.Deferred) { OriginalKitRuns = true };
    runs.AttachQuests(quests, shops);
    if (questMode != "interim") runs.QuestLockInterim = false;
    runs.CreateCharacter(Op("create"), "CNJ", "Suite");
    runs.GrantCareerExperience(Op("cnj"), "CNJ", 50L * 30 * 29);
    runs.GrantUnlockFlag(Op("flag"), "jobquest.67548");
    var gateQuests = astAbilities.Select(a => a.RequiredQuestId).Where(q => q > 0).Distinct().OrderBy(q => q).ToArray();
    if (questMode == "quests") foreach (var q in gateQuests) runs.GrantUnlockFlag(Op("q" + q), "jobquest." + q);
    runs.UnlockJob(Op("unlock"), "AST");
    runs.SelectJob(Op("select"), "AST");
    runs.GrantCareerExperience(Op("exp"), "AST", 50L * level * (level - 1));
    var view = runs.EnterFieldRun(Op("field"), "field.ast", "ast.foundation", 0x5eed1234UL);
    var run = view.Run!;
    if (run.PermanentLevelAtEntry != level) r.Bad($"setup: run level {run.PermanentLevelAtEntry} != {level}");
    var owned = run.Abilities.Keys.ToHashSet(StringComparer.Ordinal);
    r.Owned = owned.Count;
    // K1
    var expected = new HashSet<string>(ownedByLevel[level], StringComparer.Ordinal);
    if (questMode == "noquest")
    {
        var locked = astAbilities.Where(a => a.RequiredQuestId > 0).Select(a => a.Id).ToHashSet();
        expected.ExceptWith(locked);
        // an evolution that needs no quest still replaces; a base the locked evolution would have replaced stays owned
        foreach (var a in astAbilities.Where(a => locked.Contains(a.Id) && a.MinPermanentLevel <= level))
            foreach (var replaced in a.Replaces)
                if (!locked.Contains(replaced) && !astAbilities.Any(e => expected.Contains(e.Id) && e.Replaces.Contains(replaced))) expected.Add(replaced);
    }
    if (!owned.SetEquals(expected))
        r.Bad($"K1 owned set differs from the kit table: extra [{string.Join(",", owned.Except(expected))}] missing [{string.Join(",", expected.Except(owned))}]");

    var rules = new CombatRules(MovementInterruptsHardcasts: true, SpecRotations: true, OriginalLimitBreak: true);
    // "dmg": the dummy hits the AST every 4 s for 30% of its maximum HP (an unavoidable 0.3 s single-target hit on the AST), so the heal side runs
    var maxHp = 0;
    if (scene == "dmg")
    {
        var probe = new CombatWorld(catalog, new EncounterDefinition("ast-probe", "probe", [new EnemyDefinition("p", "p", new CombatPoint(0, 10), 1000, true, 1, Attacks: [])]), rules: new CombatRules());
        probe.AddActor(id, run, new CombatPoint(0, -5), false, 0, 0, 0, 0, true);
        maxHp = probe.Snapshot().Actors.Single(a => a.Id == id).MaxHealth;
    }
    var enemies = scene == "aoe"
        ? Enumerable.Range(0, 3).Select(i => new EnemyDefinition("dummy" + i, "Dummy", new CombatPoint(i - 1, 10 + (i == 1 ? 1 : 0)), 50_000_000, false, 100, Attacks: [])).ToList()
        : scene == "dmg"
        ? [new EnemyDefinition("dummy0", "Dummy", new CombatPoint(0, 10), 50_000_000, true, 100,
            Attacks: [new EnemyAttackDefinition("ast-kit-hit", "single", 0.3, 4, Damage: Math.Max(1, (int)(maxHp * 0.3)), RecoverySeconds: 3.7, DamageKind: "magical")])]
        : [new EnemyDefinition("dummy0", "Dummy", new CombatPoint(0, 10), 50_000_000, true, 100, Attacks: [])];
    var world = new CombatWorld(catalog, new EncounterDefinition("ast-kit", "AST kit dummy", enemies), rules: rules) { AutoAttacks = true, LimitBreakArea = false };
    world.AddActor(id, run, new CombatPoint(0, -5), false, 0, 0, 0, 0, true);
    world.SetAutoCast(id, true);
    var client = timing == "client";
    world.SetClientTimed(id, client);
    world.SetTarget(id, "dummy0");
    var bracket = spec.For(level);
    if (bracket is null) r.Bad($"K8 no spec bracket covers Lv{level}");
    var specIds = bracket is null ? new HashSet<string>() : bracket.Lists().SelectMany(l => l.Item2).Select(e => e.Do).ToHashSet(StringComparer.Ordinal);

    long seen = 0, lastGcd = -1;
    var groupUses = new Dictionary<string, List<long>>();
    var fallback = new Dictionary<string, int>();
    string? lastDraw = null;
    long firstDraw = -1;
    var counts = new Dictionary<string, int>(StringComparer.Ordinal);
    var lsActive = false;
    long firstGcd = -1, firstDivination = -1, firstOracle = -1;
    var minHp = int.MaxValue;
    var heals = new Dictionary<string, int>(StringComparer.Ordinal);
    for (var t = 0; t < seconds * T; t++)
    {
        world.Advance();
        var snap = world.Snapshot();
        var self = snap.Actors.Single(a => a.Id == id);
        foreach (var e in snap.Events.Where(e => e.Sequence > seen))
        {
            seen = e.Sequence;
            if (e.ActorId != id) continue;
            if (e.Kind == "cast-cancelled") r.Bad($"K5 tick {e.Tick} {e.AbilityId} cancelled: {e.Detail}");
            if (e.Kind == "limit-break-used") r.Bad($"K2 tick {e.Tick} limit break {e.AbilityId}");
            if (!client && e.Kind is "cast-started" or "utility-used" && e.AbilityId is { } used) Use(used, e.Tick, self, null);
        }
        Check(self, snap.Tick);
        if (!client) continue;
        if (world.PendingIntent(id) is not { } intent) continue;
        var before = self;
        var (result, _) = world.ConfirmIntent(id, intent.AbilityId, intent.TargetId);
        if (!result.Accepted) { r.Bad($"K5 tick {snap.Tick} confirm of {intent.AbilityId} refused: {result.Reason}"); continue; }
        if (result.Reason == "fizzled") continue;
        var after = world.Snapshot().Actors.Single(a => a.Id == id);
        Use(intent.AbilityId, snap.Tick, before, after);
    }
    foreach (var (fid, count) in fallback) r.Info.Add($"K8 GCD outside the spec bracket (previous-planner fallback): {fid} x{count}");
    // K9 identity
    int C(string a) => counts.GetValueOrDefault(a);
    if (scene == "st" && questMode != "noquest" && seconds >= 90)
    {
        if (firstDraw < 0 || firstDraw > 15 * T + T) r.Bad($"K9 first draw at tick {firstDraw} (want within 15 s)");
        if (astAbilities.Where(a => cardGauge.ContainsKey(a.Id)).Sum(a => C(a.Id)) == 0) r.Bad("K9 no card played");
        if (level >= 50 && C("ast.divination") == 0) r.Bad("K9 占卜 never used at Lv50+");
        if (level >= 70 && C("ast.lord_of_crowns") == 0) r.Bad("K9 王冠之領主 never used at Lv70+");
        if (level >= 92 && C("ast.oracle") == 0) r.Bad("K9 神諭 never used at Lv92+");
        var dots = C("ast.combust") + C("ast.combust_ii") + C("ast.combust_iii");
        if (dots == 0 || dots > seconds / 27 + 1) r.Bad($"K9 DoT family used {dots} times in {seconds} s");
    }
    if (r.Uses.Count == 0) r.Bad("K9 no action");
    // K11 heal side (dummy that hits): never dies, heals something, every heal use passed K2-K6 above
    if (scene == "dmg")
    {
        if (minHp <= 0) r.Bad($"K11 the AST died (minimum HP {minHp})");
        if (heals.Count == 0) r.Bad("K11 no heal used while taking damage");
        r.Info.Add($"K11 min HP {minHp}/{maxHp}; heals {string.Join(" ", heals.Select(h => h.Key.Replace("ast.", "") + "x" + h.Value))}");
        if (level >= 100 && C("ast.sun_sign") == 0) r.Bad("K11 太陽星座 never used at Lv100");
    }
    // K12 opener shape (web-informed S3: DoT / filler first, 占卜 after the third GCD, 神諭 right after 占卜 from 92)
    if (scene == "st" && timing == "client" && questMode == "interim")
    {
        var first = r.Uses.Select(u => u.Split('@')[0]).FirstOrDefault(u => sheet.Actions[catalog.Ability(u).SourceActionIds[0]].Gcd);
        if (first is null || !first.StartsWith("ast.combust", StringComparison.Ordinal)) r.Bad($"K12 first GCD {first} (want the 燒灼 family)");
        if (level >= 50 && (firstDivination < 0 || firstDivination - firstGcd < 5 * T - 1 || firstDivination - firstGcd > 12 * T))
            r.Bad($"K12 first 占卜 {(firstDivination - firstGcd) / (double)T:0.0} s after the first GCD (want 5-12 s)");
        if (level >= 92 && (firstOracle < firstDivination || firstOracle - firstDivination > 3 * T))
            r.Bad($"K12 first 神諭 {(firstOracle - firstDivination) / (double)T:0.0} s after 占卜 (want 0-3 s)");
    }
    return r;

    void Check(ActorSnapshot self, long tick)
    {
        if (self.Mana < 0 || self.Mana > self.MaxMana) r.Bad($"K3 tick {tick} MP {self.Mana}/{self.MaxMana}");
        if (self.Health < 0 || self.Health > self.MaxHealth) r.Bad($"K3 tick {tick} HP {self.Health}/{self.MaxHealth}");
        minHp = Math.Min(minHp, self.Health);
        foreach (var (name, res) in self.Resources ?? new Dictionary<string, ResourceSnapshot>())
            if (res.Value < 0 || res.Maximum > 0 && res.Value > res.Maximum) r.Bad($"K3 tick {tick} gauge {name} {res.Value}/{res.Maximum}");
        var ls = self.EffectStatuses?.Any(s => s.Name == "光速" && s.TargetId == id) == true;
        lsActive = ls;
    }

    int G(ActorSnapshot s, string gauge) => s.Resources?.GetValueOrDefault(gauge)?.Value ?? 0;

    void Use(string abilityId, long tick, ActorSnapshot before, ActorSnapshot? after)
    {
        r.Uses.Add(abilityId + "@" + tick);
        counts[abilityId] = counts.GetValueOrDefault(abilityId) + 1;
        var ability = catalog.Ability(abilityId);
        // K2
        if (!owned.Contains(abilityId)) r.Bad($"K2 tick {tick} {abilityId} not owned");
        var actionId = ability.SourceActionIds.FirstOrDefault();
        if (!sheet.Actions.TryGetValue(actionId, out var rec)) { r.Bad($"K2 {abilityId}: Action {actionId} not in the AST sheet export"); return; }
        if (rec.UnlockLevel > level) r.Bad($"K2 tick {tick} {abilityId} (Action {actionId}) unlocks at Lv{rec.UnlockLevel} > {level}");
        if (rec.UnlockLink > 0 && questMode == "noquest") r.Bad($"K2 tick {tick} {abilityId} needs quest {rec.UnlockLink}, not done");
        if (rec.LimitBreakTier is not null) r.Bad($"K2 tick {tick} limit break {abilityId}");
        // K3 MP
        var cost = before.SkillManaCosts?.GetValueOrDefault(abilityId) ?? 0;
        if (cost > before.Mana) r.Bad($"K3 tick {tick} {abilityId} with {before.Mana} MP below its cost {cost}");
        // K4 timing
        if (Gameplay(ability, "healPotency") > 0 || ability.Tags.Contains("heal")) heals[abilityId] = heals.GetValueOrDefault(abilityId) + 1;
        if (abilityId == "ast.divination" && firstDivination < 0) firstDivination = tick;
        if (abilityId == "ast.oracle" && firstOracle < 0) firstOracle = tick;
        if (rec.Gcd)
        {
            if (firstGcd < 0) firstGcd = tick;
            r.Gcds++;
            if (lastGcd >= 0 && tick - lastGcd < 150 - 1) r.Bad($"K4 tick {tick} GCD {abilityId} {tick - lastGcd} ticks after the previous GCD");
            lastGcd = tick;
        }
        else r.Ogcds++;
        if (rec.CooldownGroup != 58 || !rec.Gcd)
        {
            var key = "cg" + rec.CooldownGroup;
            var (recastSeconds, charges) = Timing(actionId, level, rec.RecastSeconds, rec.MaxCharges);
            var recast = (long)Math.Round(recastSeconds * T);
            var list = groupUses.TryGetValue(key, out var l0) ? l0 : groupUses[key] = [];
            if (list.Count >= charges && tick - list[^charges] < recast - 1)
                r.Bad($"K4 tick {tick} {abilityId} group {key}: {charges} charge(s) used {tick - list[^charges]} ticks ago, recast {recast}");
            list.Add(tick);
        }
        // K6 gauges (alternation from the use order in both timings; gauge values need the confirm-time snapshots of the client timing)
        if (abilityId is "ast.astral_draw" or "ast.umbral_draw")
        {
            if (firstDraw < 0) firstDraw = tick;
            if (lastDraw == abilityId) r.Bad($"K6 tick {tick} {abilityId} twice in a row");
            lastDraw = abilityId;
        }
        if (after is not null)
        {
            if (abilityId == "ast.astral_draw" || abilityId == "ast.umbral_draw")
            {
                var astral = abilityId == "ast.astral_draw";
                if (astral && G(before, "umbralDraw") != 0) r.Bad($"K6 tick {tick} 星極抽卡 with 靈極抽卡 pending");
                if (!astral && G(before, "umbralDraw") != 1) r.Bad($"K6 tick {tick} 靈極抽卡 without the 星極抽卡 before it");
                foreach (var g in astral ? astralSet : umbralSet)
                {
                    var want = g is "lord" or "lady" ? (level >= 70 ? 1 : 0) : 1;
                    if (G(after, g) != want) r.Bad($"K6 tick {tick} after {abilityId} gauge {g} = {G(after, g)}, want {want}");
                }
                foreach (var g in astral ? umbralSet : astralSet)
                    if (G(after, g) != 0) r.Bad($"K6 tick {tick} after {abilityId} the other set's gauge {g} = {G(after, g)}");
                if (G(after, "umbralDraw") != (astral ? 1 : 0)) r.Bad($"K6 tick {tick} after {abilityId} 靈極抽卡 gauge {G(after, "umbralDraw")}");
                var want20 = Math.Min(before.MaxMana, before.Mana + (int)Math.Floor(before.MaxMana * 0.2));
                if (after.Mana < want20) r.Bad($"K6 tick {tick} {abilityId} MP {before.Mana} -> {after.Mana}, want >= {want20}");
            }
            if (cardGauge.TryGetValue(abilityId, out var gauge))
            {
                if (G(before, gauge) != 1) r.Bad($"K6 tick {tick} {abilityId} played with gauge {gauge} = {G(before, gauge)}");
                if (G(after, gauge) != 0) r.Bad($"K6 tick {tick} {abilityId} left gauge {gauge} = {G(after, gauge)}");
            }
            if (abilityId == "ast.oracle")
            {
                if (level < 92) r.Bad($"K6 tick {tick} 神諭 below Lv92");
                if (!(before.EffectStatuses?.Any(s => s.Name == "神諭預備" && s.TargetId == id) ?? false)) r.Bad($"K6 tick {tick} 神諭 without 神諭預備");
                if (after.EffectStatuses?.Any(s => s.Name == "神諭預備" && s.TargetId == id) ?? false) r.Bad($"K6 tick {tick} 神諭 left 神諭預備");
            }
            if (abilityId == "ast.sun_sign")
            {
                if (!(before.EffectStatuses?.Any(s => s.Name == "太陽星座預備" && s.TargetId == id) ?? false)) r.Bad($"K6 tick {tick} 太陽星座 without 太陽星座預備");
                if (after.EffectStatuses?.Any(s => s.Name == "太陽星座預備" && s.TargetId == id) ?? false) r.Bad($"K6 tick {tick} 太陽星座 left 太陽星座預備");
            }
            if (abilityId == "ast.neutral_sect" && level >= 100 && !(after.EffectStatuses?.Any(s => s.Name == "太陽星座預備" && s.TargetId == id) ?? false))
                r.Bad($"K6 tick {tick} 中間學派 at Lv100 did not grant 太陽星座預備");
            if (abilityId == "ast.divination" && level >= 92 && !(after.EffectStatuses?.Any(s => s.Name == "神諭預備" && s.TargetId == id) ?? false))
                r.Bad($"K6 tick {tick} 占卜 at Lv{level} did not grant 神諭預備");
            // K7 光速
            if (rec.Gcd && rec.CastSeconds is > 0 and <= 2.5)
            {
                var ls = before.EffectStatuses?.Any(s => s.Name == "光速" && s.TargetId == id) == true;
                var instant = after.Cast is null;
                if (ls && !instant) r.Bad($"K7 tick {tick} {abilityId} ({rec.CastSeconds} s) started a cast inside 光速");
                if (ls) r.LightspeedInstant++;
                if (!ls && before.InstantCharges == 0 && instant && abilityId != "ast.ascend") r.Bad($"K7 tick {tick} {abilityId} ({rec.CastSeconds} s) instant without 光速");
            }
        }
        // K8
        if (Gameplay(ability, "potency") > 0 && !specIds.Contains(abilityId))
        {
            if (!rec.Gcd) r.Bad($"K8 tick {tick} off-GCD damage {abilityId} not in the Lv{level} spec bracket");
            else fallback[abilityId] = fallback.GetValueOrDefault(abilityId) + 1;
        }
    }
}

static double Gameplay(AbilityDefinition a, string key) =>
    a.Gameplay.ValueKind == JsonValueKind.Object && a.Gameplay.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.Number ? v.GetDouble() : 0;

static string FindUp(string from)
{
    for (var d = new DirectoryInfo(from); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, "docs", "MASTER-SPEC-V3.1.md"))) return d.FullName;
    throw new InvalidOperationException("project root not found above " + from);
}

sealed class Result
{
    public string Name { get; init; } = "";
    public int Owned { get; set; }
    public int Gcds { get; set; }
    public int Ogcds { get; set; }
    public int LightspeedInstant { get; set; }
    public List<string> Uses { get; } = [];
    public List<string> Fail { get; } = [];
    public List<string> Info { get; } = [];
    public void Bad(string m) { if (Fail.Count < 40) Fail.Add(m); }
}
