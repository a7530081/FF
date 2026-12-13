using Reimagined.Doh;

// Offline replay of the stage-1 crafting / gathering / hand-over rules against the shipped stage1.json (argv[0] = repo root, default: walk up).
// The TestValues provider below holds TEST VALUES ONLY (round numbers chosen for the checks, not game values); they never ship as rules.

var root = args.Length > 0 ? args[0] : FindRoot();
var data = DohData.Load(Path.Combine(root, DohData.RelativePath));
var pass = 0; var fail = 0;
void Check(string name, bool ok) { if (ok) pass++; else fail++; Console.WriteLine((ok ? "PASS " : "FAIL ") + name); }
bool On() => true; bool Off() => false;
var rolls = new Queue<int>();
var clock = new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero);
DateTimeOffset Clock() => clock;
int Roll(int n) => rolls.Count > 0 ? rolls.Dequeue() : 0;
var open = new OpenValues();
var test = new TestValues();

// --- data (MEASURED via build_stage1.py; names verbatim) ---
Check("data: 11 DoH/DoL classes, WVR = 13 裁縫師 craftType 5", data.Classes.Count == 11 && data.Classes["WVR"] is { ClassJob: 13, Name: "裁縫師", CraftType: 5 });
Check("data: MIN 16 採掘師 gatherer, FSH 18 漁師", data.Classes["MIN"] is { ClassJob: 16, Role: "gatherer" } && data.Classes["FSH"].Name == "漁師");
Check("data: recipe 464 = 草線 x2 from 莫柯草 x2 + 雷之碎晶 x1 (CraftType 5, Lv1)",
    data.Recipes[464] is { CraftType: 5, Result: 5333, AmountResult: 2, ClassJobLevel: 1 } r464 && r464.Ingredients.SequenceEqual(new[] { new DohIngredient(5341, 2), new DohIngredient(6, 1) })
    && data.ItemNames[5333] == "草線" && data.ItemNames[5341] == "莫柯草" && data.ItemNames[6] == "雷之碎晶");
Check("data: 464 window maxima (INFERRED formula) 9 / 80 / 40", data.Recipes[464] is { MaxProgress: 9, MaxQuality: 80, MaxDurability: 40 });
Check("data: 製作 is CraftAction 100001 (CRP) / 100060 (WVR), Lv1, CP 0", data.CraftAction("WVR", 100060) is { Id: 100001, Name: "製作", Level: 1, CpCost: 0 });
Check("data: 加工 Lv5 CP 18 效率 100; 精修 restores 30", data.CraftActions.Single(a => a.Name == "加工") is { Level: 5, CpCost: 18, TextEfficiency: 100 }
    && data.CraftActions.Single(a => a.Name == "精修") is { Level: 7, CpCost: 88, TextRestoreDurability: 30 });
Check("data: every stage-1 crafter hand-over item has a recipe of that class", data.Quests.Values.Where(q => q.Kind == "item-hand-over" && data.Classes[q.Class].Role == "crafter")
    .All(q => q.Requirements.All(r => data.Recipes.Values.Any(x => x.Result == r.Item && x.CraftType == data.Classes[q.Class].CraftType))));
Check("data: intro talk quests carry CLASSJOB = their class (66070 -> 13, 66133 -> 16, 66643 -> 18)",
    data.Quests[66070].ClassJobParam == 13 && data.Quests[66133].ClassJobParam == 16 && data.Quests[66643].ClassJobParam == 18);
Check("data: point 30409 = territory 141 無刺盆地 採掘 base 153 Lv5, slot 0 = 銅礦", data.Points[30409] is { Territory: 141, PlaceName: "無刺盆地", GatheringType: 0, BaseLevel: 5 } p
    && data.GatherItems[p.BaseItems[0]].Item == 5106 && data.ItemNames[5106] == "銅礦");

// --- switch ---
var craftOff = new CraftingStage1(data, test, Roll, Off);
var bag = new Bag(); bag.Add(5341, 2, false); bag.Add(6, 1, false);
Check("switch off: start refused doh-disabled, bag untouched", craftOff.Start("WVR", new DohStats(1), 464, bag).Reason == "doh-disabled" && bag.Count(5341, false) == 2);
Check("switch off: gathering and hand-over refused", new GatheringStage1(data, test, Roll, new DohNodeStates(Clock), Off).Open("MIN", new DohStats(1), 30409, 141).Reason == "doh-disabled"
    && DohHandOver.Check(data, 66135, bag, Off) == "doh-disabled");

// --- crafting validation ---
var craftOpen = new CraftingStage1(data, open, Roll, On);
Check("start: MIN is not a crafter", craftOpen.Start("MIN", new DohStats(1), 464, bag).Reason == "not-a-crafter");
Check("start: BSM cannot craft a 裁縫 recipe", craftOpen.Start("BSM", new DohStats(1), 464, bag).Reason == "class");
Check("start: 草布馬褲 477 needs Lv4", craftOpen.Start("WVR", new DohStats(3), 477, bag).Reason == "level");
var noCrystal = new Bag(); noCrystal.Add(5341, 2, false);
Check("start: missing 雷之碎晶 -> materials", craftOpen.Start("WVR", new DohStats(1), 464, noCrystal).Reason == "materials");
var st = craftOpen.Start("WVR", new DohStats(1, Cp: 180), 464, bag);
Check("start: ok, durability 40, nothing taken yet", st.Ok && st.State is { Durability: 40, Progress: 0 } && bag.Count(5341, false) == 2);
var step = craftOpen.Step(st.State!, 100060, bag);
Check("step with OPEN values: refused value-open, state unchanged", step.Reason == "value-open:efficiency" && st.State!.Step == 0 && st.State.Durability == 40);
Check("step: 加工 (Lv5) refused at Lv1", craftOpen.Step(st.State!, 100061, bag).Reason == "action-level");

// --- crafting replay with TEST VALUES ---
var craft = new CraftingStage1(data, test, Roll, On);
var s1 = craft.Start("WVR", new DohStats(5, Cp: 20), 464, bag).State!;
var a1 = craft.Step(s1, 100060, bag);   // test: base progress 5 x 100% -> 5/9, durability 40 -> 30
Check("replay: 製作 -> progress 5, durability 30", a1.Ok && s1 is { Progress: 5, Durability: 30, Status: SynthesisStatus.InProgress });
var a2 = craft.Step(s1, 100061, bag);   // 加工 CP 18: quality +10
Check("replay: 加工 -> quality 10, CP 2", a2.Ok && s1 is { Quality: 10, Cp: 2 });
Check("replay: second 加工 refused for CP", craft.Step(s1, 100061, bag).Reason == "cp");
rolls.Enqueue(99);                       // HQ roll vs test 10% -> NQ
var a3 = craft.Step(s1, 100060, bag);
Check("replay: 製作 completes 草線 x2 NQ, materials taken, exp from provider", a3.Ok && s1.Status == SynthesisStatus.Completed && a3 is { ItemGranted: 5333, AmountGranted: 2, Hq: false, Exp: 7 }
    && bag.Count(5333, false) == 2 && bag.Count(5341, false) == 0 && bag.Count(6, false) == 0);
Check("replay: completed synthesis refuses steps", craft.Step(s1, 100060, bag).Reason == "not-in-progress");

var bag2 = new Bag(); bag2.Add(5341, 2, false); bag2.Add(6, 1, false);
var s2 = craft.Start("WVR", new DohStats(9, Cp: 200), 464, bag2).State!;
rolls.Enqueue(70);                       // 高速製作 成功率 50 (tooltip): roll 70 misses
var m = craft.Step(s2, 100368, bag2);
Check("replay: 高速製作 miss costs durability, no progress", m.Ok && !m.StepSucceeded && s2 is { Progress: 0, Durability: 30 });
Check("replay: 精修 restores up to max (30+30 capped 40), CP 88", craft.Step(s2, 100062, bag2).Ok && s2 is { Durability: 40, Cp: 112 });
var lowBase = new TestValues { Progress = 1 };
var craftLow = new CraftingStage1(data, lowBase, Roll, On);
var s3 = craftLow.Start("WVR", new DohStats(1), 464, bag2).State!;
DohResult last = null!;
for (var i = 0; i < 4; i++) last = craftLow.Step(s3, 100060, bag2);
Check("replay: durability 0 before full progress -> Failed; loss from provider (test: 1 莫柯草)", s3.Status == SynthesisStatus.Failed && last.Ok
    && bag2.Count(5341, false) == 1 && bag2.Count(6, false) == 1);
var bag6 = new VanishBag(); bag6.Add(5341, 2, false); bag6.Add(6, 1, false);
var s6 = craft.Start("WVR", new DohStats(5, Cp: 20), 464, bag6).State!;
craft.Step(s6, 100060, bag6);
bag6.Vanish(6);                          // the crystal leaves the bag between Start and the completing step
var f6 = craft.Step(s6, 100060, bag6);
Check("replay: a material missing at completion refuses with nothing removed (no partial take)", f6.Reason == "materials-changed"
    && bag6.Count(5341, false) == 2 && bag6.Count(5333, false) == 0 && s6.Status == SynthesisStatus.InProgress);
var s4 = craftOpen.Start("WVR", new DohStats(1), 464, bag2);
Check("start after a loss: materials short -> refused", s4.Reason == "materials");
var bag3 = new Bag(); bag3.Add(5341, 2, false); bag3.Add(6, 1, false);
var s5 = craftOpen.Start("WVR", new DohStats(1), 464, bag3).State!;
var c5 = craftOpen.Cancel(s5, bag3);
Check("cancel with OPEN loss: cancelled, nothing taken, note recorded", c5.Ok && s5.Status == SynthesisStatus.Cancelled && bag3.Count(5341, false) == 2
    && c5.Notes!.Any(n => n.StartsWith("value-open:failure-loss")));

// --- gathering ---
var gOpen = new GatheringStage1(data, open, Roll, new DohNodeStates(Clock), On);
Check("gather: OPEN attempts -> refused", gOpen.Open("MIN", new DohStats(1), 30409, 141).Reason == "value-open:attempts");
var nodes = new DohNodeStates(Clock);
var gather = new GatheringStage1(data, test, Roll, nodes, On);
Check("gather: BTN cannot use a 採掘 point", gather.Open("BTN", new DohStats(1), 30409, 141).Reason == "type");
Check("gather: wrong territory", gather.Open("MIN", new DohStats(1), 30409, 140).Reason == "territory");
Check("gather: WVR is not a gatherer", gather.Open("WVR", new DohStats(1), 30409, 141).Reason == "not-a-gatherer");
var v = gather.Open("MIN", new DohStats(4, Gp: 60), 30409, 141).Visit!;
Check("gather: visit lists 銅礦 in slot 0, attempts from provider", v.Items.Any(x => x.Slot == 0 && x.Item.Item == 5106) && v.AttemptsLeft == 4);
Check("gather: 敏銳視野 (Lv4, GP 50) +5", gather.UseAction(v, 235).Ok && v is { Gp: 10, ChanceBonus: 5 });
Check("gather: second 敏銳視野 refused for GP", gather.UseAction(v, 235).Reason == "gp");
Check("gather: 敏銳視野II needs Lv5", gather.UseAction(v, 237).Reason == "action-level");
var gbag = new Bag();
rolls.Enqueue(84);   // test chance 80 + 5 = 85 -> roll 84 hits
var g1 = gather.Attempt(v, 0, gbag);
rolls.Enqueue(85);   // 85 misses
var g2 = gather.Attempt(v, 0, gbag);
Check("gather: hit grants 1 銅礦, miss grants nothing, attempts 2 left", g1 is { Ok: true, Reason: null, Hit: true, Item: 5106, Amount: 1 } && g2 is { Ok: true, Reason: null, Hit: false, Amount: 0 } && gbag.Count(5106, false) == 1 && v.AttemptsLeft == 2);
gather.Attempt(v, 0, gbag); gather.Attempt(v, 0, gbag);
Check("gather: node closes after the last attempt", v.Closed && gather.Attempt(v, 0, gbag).Reason == "node-closed" && gbag.Count(5106, false) == 3);
Check("gather: re-opening a depleted point is refused (state outlives the visit)", gather.Open("MIN", new DohStats(4, Gp: 60), 30409, 141).Reason == "node-depleted");
clock = clock.AddSeconds(59);
Check("gather: still depleted 1 s before the provider's respawn", gather.Open("MIN", new DohStats(4), 30409, 141).Reason == "node-depleted");
clock = clock.AddSeconds(1);
Check("gather: after respawn the point opens with full attempts", gather.Open("MIN", new DohStats(4), 30409, 141) is { Ok: true, Visit.AttemptsLeft: 4 });
var nodesOpen = new DohNodeStates(Clock);
var gNoRespawn = new GatheringStage1(data, new TestValues { Respawn = null }, Roll, nodesOpen, On);
var vr = gNoRespawn.Open("MIN", new DohStats(4), 30409, 141).Visit!;
for (var i = 0; i < 4; i++) gNoRespawn.Attempt(vr, 0, gbag);
clock = clock.AddDays(365);
Check("gather: OPEN respawn keeps the point depleted", gNoRespawn.Open("MIN", new DohStats(4), 30409, 141).Reason == "node-depleted");
var nodesPart = new DohNodeStates(Clock);
var gPart = new GatheringStage1(data, test, Roll, nodesPart, On);
var vp = gPart.Open("MIN", new DohStats(4), 30409, 141).Visit!;
gPart.Attempt(vp, 0, gbag);
Check("gather: leaving and re-opening resumes the remaining attempts (3), not a fresh node", gPart.Open("MIN", new DohStats(4), 30409, 141) is { Ok: true, Visit.AttemptsLeft: 3 });
var nodesTwo = new DohNodeStates(Clock);
var gTwo = new GatheringStage1(data, new TestValues { Respawn = null }, Roll, nodesTwo, On);
var va = gTwo.Open("MIN", new DohStats(4), 30409, 141).Visit!;
var vb = gTwo.Open("MIN", new DohStats(4), 30409, 141).Visit!;
var tbag = new Bag();
for (var i = 0; i < 4; i++) gTwo.Attempt(va, 0, tbag);
var afterB = gTwo.Attempt(vb, 0, tbag);
Check("gather: two visits opened at once share one count (second visit refused after the first exhausts the point)",
    afterB is { Ok: false, Reason: "node-closed" } && tbag.Count(5106, false) == 4 && gTwo.Open("MIN", new DohStats(4), 30409, 141).Reason == "node-depleted");

// --- hand-over (inventory item) ---
var hb = new Bag(); hb.Add(5106, 9, false);
Check("hand-over 66135: 9 銅礦 < 10 -> items", DohHandOver.Check(data, 66135, hb, On) == "items");
hb.Add(5106, 1, true);
Check("hand-over 66135: 9 NQ + 1 HQ satisfies NQ_OR_HQ x10; take removes NQ first", DohHandOver.Take(data, 66135, hb, On) is null && hb.Count(5106, false) == 0 && hb.Count(5106, true) == 0);
Check("hand-over: talk quest has no item requirement", DohHandOver.Check(data, 66070, hb, On) == "no-item-requirement");

Console.WriteLine($"DOH STAGE1 CHECKS {pass}/{pass + fail}");
return fail == 0 ? 0 : 1;

static string FindRoot()
{
    for (var d = new DirectoryInfo(AppContext.BaseDirectory); d is not null; d = d.Parent)
        if (File.Exists(Path.Combine(d.FullName, DohData.RelativePath))) return d.FullName;
    throw new InvalidOperationException("repo root with " + DohData.RelativePath + " not found; pass it as argv[0]");
}

sealed class TestValues : IDohValues
{
    public int Progress { get; init; } = 5;
    public int? BaseProgress(DohRecipe r, DohStats s) => Progress;
    public int? BaseQuality(DohRecipe r, DohStats s) => 10;
    public int? Efficiency(DohCraftAction a, int level) => 100;
    public int? DurabilityCost(DohCraftAction a) => 10;
    public int? HqPercent(int quality, int maxQuality) => 10;
    public int? CraftExp(DohRecipe r, int level) => 7;
    public IReadOnlyList<DohIngredient>? FailureLoss(DohRecipe r, bool cancelled) => [new DohIngredient(r.Ingredients[0].Item, 1)];
    public int? GatherAttempts(DohPoint p, DohStats s) => 4;
    public int? GatherChance(DohGatherItem i, DohPoint p, DohStats s) => 80;
    public int? GatherYield(DohGatherItem i, DohStats s) => 1;
    public int? GatherExp(DohGatherItem i, DohStats s) => 3;
    public int? Respawn { get; init; } = 60;
    public int? NodeRespawnSeconds(DohPoint p) => Respawn;
}

sealed class VanishBag : Bag { public void Vanish(int item) => Remove(item, Count(item, false), false); }

class Bag : IDohBag
{
    private readonly Dictionary<(int, bool), int> n = new();
    public int Count(int item, bool hq) => n.GetValueOrDefault((item, hq));
    public bool Remove(int item, int count, bool hq) { if (Count(item, hq) < count) return false; n[(item, hq)] = Count(item, hq) - count; return true; }
    public bool CanAdd(int item, int count, bool hq) => true;
    public void Add(int item, int count, bool hq) => n[(item, hq)] = Count(item, hq) + count;
}
