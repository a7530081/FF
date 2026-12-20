using System.Text.Json;

namespace Reimagined.Runs;

// Quest ids do not follow battle order. Keep each crew, crash cylinder and combat
// binding together. Prompt scene 13 on the Flames crew is an inferred reassignment.
public sealed record CompanyRescue(int Quest,int Battle,int Zone,int Arena,int Cfc,int Issuer,int Officer,int Crew,
    int Site,int Prompt,int Range,double X,double Y,double Z,double Radius,double HalfHeight)
{
    public static CompanyRescue? For(int id) => id switch
    {
        66216=>new(id,46,152,277,340,1004884,1002394,1004886,4126725,6,4126642,51.8288,14.50813,479.1917,13.65084,8.351384),
        66217=>new(id,48,135,279,342,1004885,1002388,1004888,4126875,6,4126868,367.5927,81.19747,-366.9415,16.96821,13.75731),
        66218=>new(id,47,140,278,341,1004883,1002391,1004887,4126792,13,4126799,188.8474,52.59262,-44.04595,14.177,14.94599),
        _=>null
    };

    public bool Enabled => QuestBattlePrompt.On && !QuestBattlePrompt.StrictBind && QuestRangeTable.SwitchOn &&
        new[]{$"OF_QB{Battle}","OF_QUEST_RANGE_FALLBACK","OF_ROOM_WARP","OF_QUEST_VARS","OF_SCENES_NEW"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        !QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QB_WIRE")).Overlaps(["noenemies","seq=early"]);

    public bool Matches(QuestDef q) => q.Id==Quest && q.IsTrial && q.Previous.SequenceEqual([66047]) &&
        q.IssuerNpc==Issuer && q.ReceiverNpc==Officer && q.Rewards.OptionalItems.Count==0 &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,255]) &&
        q.Step(1) is {Type:"talk"} brief && brief.TargetNpcs.SequenceEqual([Officer]) &&
        q.Step(2) is {Type:"quest-battle"} stage && stage.QuestBattleId==Battle && stage.TargetNpcs.SequenceEqual([Crew]) &&
        q.Step(255) is {Type:"report"} report && report.TargetNpcs.SequenceEqual([Officer]);

    public bool Binding(JsonElement b)
    {
        try
        {
            static int N(JsonElement e,string key)=>e.GetProperty(key).GetInt32();
            if ((N(b,"questBattleId"),N(b,"hostTerritoryId"),N(b,"territoryTypeId"),N(b,"cfc"),N(b,"levelSync"))!=(Battle,Zone,Arena,Cfc,24) ||
                (N(b,"promptSeq"),N(b,"battleSeq"),N(b,"promptScene"),N(b,"requestKind"),N(b,"resultSequence"))!=(2,2,Prompt,10,255)) return false;
            var actor=b.GetProperty("promptActors").EnumerateArray().Single();
            if (actor.GetProperty("kind").GetString()!="npc" || N(actor,"id")!=Crew || N(actor,"levelRow")!=Site) return false;
            var allies=b.GetProperty("scriptAllies").EnumerateArray().ToArray();
            (int,int,int)[] expected=Battle switch
            {
                46=>[(4103768,1017,1001),(4103769,1018,1176),(4103770,1019,999)],
                47=>[(4105366,1024,994),(4105365,1025,1006),(4105364,1026,1005)],
                _=>[(4105799,1030,1003),(4105800,1031,1002),(4105801,1032,1004)]
            };
            var enemies=b.GetProperty("enemies").EnumerateArray().ToArray();
            var waves=b.GetProperty("scriptWaves").EnumerateArray().ToArray();
            if (!waves.Select(w=>w.GetArrayLength()).SequenceEqual([2,2,4,1]) ||
                !waves.SelectMany(w=>w.EnumerateArray()).Select(p=>p.GetString()).Order()
                    .SequenceEqual(enemies.Select(e=>e.GetProperty("param").GetString()).Order())) return false;
            return allies.Select(a=>(N(a,"levelRow"),N(a,"bnpcBaseId"),N(a,"bnpcNameId"))).SequenceEqual(expected) &&
                allies.Select(a=>a.GetProperty("role").GetString()).SequenceEqual(["tank","healer","damage"]) &&
                allies.All(a=>N(a,"wave")==1 && !string.IsNullOrWhiteSpace(a.GetProperty("name").GetString()) &&
                    !string.IsNullOrWhiteSpace(a.GetProperty("param").GetString()) && double.IsFinite(a.GetProperty("yaw").GetDouble()) &&
                    a.GetProperty("position").GetArrayLength()==3 && a.GetProperty("position").EnumerateArray().All(n=>double.IsFinite(n.GetDouble()))) &&
                enemies.Length==9 && enemies.Select(e=>N(e,"levelRow")).Distinct().Count()==9 &&
                enemies.Select(e=>e.GetProperty("param").GetString()).Distinct().Count()==9;
        }
        catch (Exception e) when (e is KeyNotFoundException or InvalidOperationException or ArgumentException or FormatException)
        { return false; }
    }
}

/// <summary>
/// E26-ranges part A (switch OF_QUEST_RANGE=1, default off): one row of data/original-client/quests/range-triggers.json
/// (tools/original-client/quests/build_range_triggers.py): a quest range listener (listener 5000000, TC Level row of Type 49).
/// MEASURED-static: the row, its sequence, the client's own accept gate (the range is no longer accepted once <see cref="Counter"/>
/// reaches <see cref="Threshold"/>). INFERRED TRIAL: that the server's effect is "set that counter" (<see cref="ServerEffect"/>
/// "set-counter"); what a range event must really do is OPEN. Engineering model only; nothing here was accepted by the client.
/// </summary>
public sealed record QuestRangeRow(int QuestId, int Seq, int LevelRow, int EventType, int Territory, string? Counter, int Threshold, string ServerEffect);

public sealed class QuestRangeTable
{
    public const string RelativePath = "data/original-client/quests/range-triggers.json";
    public const string Switch = "OF_QUEST_RANGE";
    /// <summary>EventStart type of a "within range" listener row (MEASURED-static type constant; 11 = outside range).</summary>
    public const int WithinRange = 10;

    /// <summary>The switch as the environment has it now. Read once per host instance (Bridge field), never cached in a static.</summary>
    public static bool SwitchOn => Environment.GetEnvironmentVariable(Switch) == "1";

    private readonly List<QuestRangeRow> rows;
    public IReadOnlyList<QuestRangeRow> Rows => rows;
    public QuestRangeTable(IEnumerable<QuestRangeRow> source) { rows = source.ToList(); }

    /// <summary>Every row of the quest for that Level row (one range can have a within and an outside row).</summary>
    public IEnumerable<QuestRangeRow> Find(int questId, int levelRow) => rows.Where(r => r.QuestId == questId && r.LevelRow == levelRow);

    /// <summary>Every row of the data file; an empty table when the file is missing or unreadable (the reason goes to <paramref name="issues"/>).</summary>
    public static QuestRangeTable Load(string projectRoot, List<string>? issues = null)
    {
        var path = Path.Combine(projectRoot, RelativePath);
        if (!File.Exists(path)) { issues?.Add($"{RelativePath} missing (run tools/original-client/quests/build_range_triggers.py)"); return new QuestRangeTable([]); }
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
            var list = new List<QuestRangeRow>();
            foreach (var r in doc.RootElement.GetProperty("rows").EnumerateArray())
            {
                var counter = r.GetProperty("counter").ValueKind == JsonValueKind.String ? r.GetProperty("counter").GetString() : null;
                var threshold = r.GetProperty("threshold").ValueKind == JsonValueKind.Number ? r.GetProperty("threshold").GetInt32() : 0;
                if (counter is not null && (Array.IndexOf(QuestCatalog.CounterNames, counter) < 0 || threshold is < 1 or > 15))
                    throw new InvalidDataException($"quest {r.GetProperty("questId").GetInt32()} row {r.GetProperty("levelRow").GetInt32()}: counter {counter} threshold {threshold}");
                list.Add(new QuestRangeRow(r.GetProperty("questId").GetInt32(), r.GetProperty("seq").GetInt32(), r.GetProperty("levelRow").GetInt32(),
                    r.GetProperty("eventType").GetInt32(), r.GetProperty("territory").GetInt32(), counter, threshold, r.GetProperty("serverEffect").GetString() ?? "none"));
            }
            return new QuestRangeTable(list);
        }
        catch (Exception e) when (e is JsonException or KeyNotFoundException or InvalidOperationException or InvalidDataException or FormatException or ArgumentException)
        { issues?.Add($"{RelativePath}: {e.Message}"); return new QuestRangeTable([]); }
    }
}

/// <summary>
/// E26-ranges part A: the quest op "range". Nothing here runs unless a table was attached (AttachQuestRange); without one RangeAttached is
/// false and QuestHost answers the op "unknown-op" exactly as before. One receipted mutation, like every other quest op.
/// </summary>
public sealed partial class RunService
{
    private QuestRangeTable? questRanges;

    /// <summary>Attach (or, with null, detach) the table. The host calls it only when its instance switch is on.</summary>
    public void AttachQuestRange(QuestRangeTable? table) { questRanges = table; }

    public bool RangeAttached => questRanges is not null;

    public static bool InquiryEnabled => QuestVars.On && QuestVars.SeedOn && QuestVars.CompleteAll &&
        QuestRangeTable.SwitchOn && new[]{"OF_INQUIRY","OF_SCENES_NEW","OF_QUEST_RANGE_FALLBACK","OF_QUEST_ALLOW_HANDOVER"}
            .All(k=>Environment.GetEnvironmentVariable(k)=="1") &&
        QuestBattlePrompt.ParseWire(Environment.GetEnvironmentVariable("OF_QUEST_TRIAL")).Contains("66883");

    internal static bool InquiryReady(QuestDef q) => q.Id==66883 && q.IsTrial && InquiryEnabled &&
        q.IssuerNpc==1008597 && q.ReceiverNpc==1008616 && q.Previous.SequenceEqual([66882]) &&
        q.Steps.Select(s=>s.Seq).SequenceEqual([0,1,2,3,4,5,6,7,8,255]) && q.Step(2)?.Type=="enter-area" &&
        q.Step(6) is {Type:"deliver-item"} trade && trade.TargetNpcs.Order().SequenceEqual([1001966,1001968]) &&
        q.Trade==null && QuestVars.Rule8(q,6) is {Kind:"per-target",Targets.Count:2,
            Items:[{EventItemId:2001202,Var:"UI8BL",Seed:1},{EventItemId:2001203,Var:"UI8CH",Seed:1}]} row &&
        row.Target(1001966) is {Var:"UI8BH",Threshold:1} && row.Target(1001968) is {Var:"UI8AL",Threshold:1} &&
        q.Rewards is {Gil:0,Items:[],OptionalItems:[{ItemId:5736,Count:3},{ItemId:5766,Count:3},
            {ItemId:5750,Count:3},{ItemId:5824,Count:3}]};

    // Invert the XZ basis from EVENTRANGE0. The map pin 4663960 is not the trigger.
    private static bool InquiryBox(System.Numerics.Vector3 feet)
    {
        const double ax=7.727406,az=2.070552,bx=-1.552914,bz=5.795555,det=ax*bz-az*bx;
        double x=feet.X+22.45782,z=feet.Z-84.0106;
        return Math.Abs(feet.Y-39.92665)<=6 && Math.Abs(x*bz-z*bx)<=det && Math.Abs(z*ax-x*az)<=det;
    }

    /// <summary>The player is inside the range <paramref name="levelRow"/> of an active quest (the front decided that: a client 434, or its
    /// own position check). TRIAL effect (INFERRED): the range's gate counter is set to its threshold, once; the sequence never changes here.
    /// Refusals: range-not-attached, unknown-range, unknown-quest, not-active, wrong-seq, no-server-effect (an outside-range row, a range
    /// without a counter gate, or a row the generator did not give the effect), counter-in-use (the gate counter is a kill counter of the
    /// step or its ToDo counter with a quantity above 1: QuestRules.Credit and the kill rules read those), already-credited.</summary>
    public QuestOutcome QuestRange(Operation operation, int questId, int levelRow) =>
        QuestRange(operation,questId,levelRow,0,null);

    public QuestOutcome QuestRange(Operation operation, int questId, int levelRow, int territory, System.Numerics.Vector3? feet) => store.Mutate(operation,
        new { kind = "quest-range", operation.CharacterId, questId, levelRow }, state =>
    {
        const string name = "range";
        var career = Own(state, operation);
        RequireOutsideRunOrField(state, career);
        var rules = QRules();
        if (questRanges is not { } table) return Refuse(name, questId, "range-not-attached");
        var candidates = table.Find(questId, levelRow).ToList();
        if (candidates.Count == 0) return Refuse(name, questId, "unknown-range");
        if (rules.Catalog.Find(questId) is not { } q) return Refuse(name, questId, "unknown-quest");
        var log = LogOf(career);
        if (!log.Active.TryGetValue(questId, out var p)) return Refuse(name, questId, "not-active");
        var atSeq = candidates.Where(r => r.Seq == p.Seq).ToList();
        if (atSeq.Count == 0) return Refuse(name, questId, "wrong-seq");
        if (questId==66726 && q.IsTrial)
        {
            // Local EVENTRANGE0 is an axis-aligned box. Never use its wide journal marker.
            if ((q.OfflineMoogle ? p.MoogleRoute : !p.MoogleRoute || !MoogleRouteReady) ||
                p.Seq!=2 || territory!=152 || levelRow!=4500856 ||
                atSeq is not [{EventType:10,Territory:152,Counter:"UI8AL",Threshold:1,ServerEffect:"set-counter"}] ||
                p.Counters.GetValueOrDefault("UI8AL")!=0 || feet is not {} pos ||
                !(Math.Abs(pos.X+544.0504)<=6.154797 && Math.Abs(pos.Y-12.72082)<=2.106479 &&
                    Math.Abs(pos.Z-63.53429)<=7.471802))
                return Refuse(name,questId,"invalid-escort-range");
            QuestRules.Advance(q,p);
            return new QuestOutcome(name,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        }
        if (questId==69421)
        {
            if (!QuestRules.ThunderReady(q) || !ThunderDuty.Configured(thunderResults) ||
                p.Seq!=4 || p.ThunderArrived || territory!=152 || levelRow!=8361398 ||
                atSeq is not [{EventType:QuestRangeTable.WithinRange,Territory:152,Counter:"UI8AL",Threshold:1,ServerEffect:"set-counter"}] ||
                p.Counters.GetValueOrDefault("UI8AL")!=0 || feet is not {} pos ||
                !(Math.Pow(pos.X-197.8656,2)+Math.Pow(pos.Z+221.8607,2)<=169 && Math.Abs(pos.Y+27.6116)<=4))
                return Refuse(name,questId,"invalid-thunder-range");
            p.ThunderArrived=true;
            QuestRules.Advance(q,p);
            return new QuestOutcome(name,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        }
        if (questId==66883 && q.IsTrial)
        {
            if (!InquiryReady(q) || p.Seq!=2 || territory!=131 || levelRow!=4663959 ||
                atSeq is not [{EventType:QuestRangeTable.WithinRange,Territory:131,Counter:"UI8AL",Threshold:1,ServerEffect:"set-counter"}] ||
                feet is not {} player || !InquiryBox(player))
                return Refuse(name,questId,"outside-inquiry-box");
            QuestRules.Advance(q,p);
            p.Counters.Clear();
            return new QuestOutcome(name,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        }
        if (q.IsTrial && CompanyRescue.For(questId) is {} route)
        {
            if (!route.Enabled || !route.Matches(q) || p.Seq!=2 || levelRow!=route.Range || territory!=route.Zone ||
                atSeq is not [{EventType:QuestRangeTable.WithinRange,Counter:"UI8BH",Threshold:1,ServerEffect:"set-counter"}] ||
                atSeq[0].Territory!=territory || feet is not {} spot || !(Math.Abs(spot.Y-route.Y)<=route.HalfHeight &&
                    Math.Pow(spot.X-route.X,2)+Math.Pow(spot.Z-route.Z,2)<=route.Radius*route.Radius))
                return Refuse(name,questId,"outside-company-range");
        }
        if (questId==66541)
        {
            if (!q.IsTrial || p.Seq is <5 or >7 || levelRow!=4322856+p.Seq-5 ||
                atSeq is not [{EventType:QuestRangeTable.WithinRange,Territory:156}] || territory!=156 ||
                feet is not {} pos || career.ClientTravel is not {Mounted:14,Flying:false} ride)
                return Refuse(name,questId,"workshop-ride-required");
            // l1f1 planevent EVENTRANGE0..2. Cylinder dimensions from the marker matrices.
            var (cx,cy,cz,r,h)=p.Seq switch
            {
                5 => (-169.7473,14.21898,-610.08,2.0,1.629491),
                6 => (-227.0037,13.91891,-669.4964,2.420511,1.5),
                _ => (-66.02948,3.733638,-633.1479,2.367266,1.5)
            };
            if (!(Math.Abs(pos.Y-cy)<=h && Math.Pow(pos.X-cx,2)+Math.Pow(pos.Z-cz,2)<=r*r))
                return Refuse(name,questId,"outside-workshop-range");
            if (p.Seq==7) ride.Mounted=0;
            QuestRules.Advance(q,p);
            return new QuestOutcome(name,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        }
        if (q.IsTrial && questId is 66422 or 66425 or 66475 or 66538)
        {
            // TC planevent cylinders in r1f1 and l1f1. Check host feet before arming an encounter.
            var stage=q.Step(p.Seq);
            var (site,x,y,z,radius,halfHeight,valid,reason)=questId switch
            {
                66538 => (4324033,-502.7407,-2.016007,-470.709,5.418401,3.0,
                    stage!=null && QuestRules.SaluteAmbush(q,stage),"outside-salute-range"),
                66422 => (4289908,50.78757,234.9147,348.7843,3.480394,3.139927,
                    stage!=null && QuestRules.RiderAmbush(q,stage),"outside-rider-range"),
                66425 => (4290068,4.62256,206.3307,465.748,6.430131,4.405188,
                    stage!=null && QuestRules.CargoAmbush(q,stage),"outside-cargo-range"),
                _ => (4297079,-486.5804,150.0723,-315.8756,8.533482,4.212479,
                    stage!=null && QuestRules.SnowAmbush(q,stage),"outside-snow-range")
            };
            int zone=questId==66538 ? 156 : 155;
            if (!valid || levelRow!=site || atSeq is not [{EventType:QuestRangeTable.WithinRange}] || atSeq[0].Territory!=zone ||
                territory!=zone || feet is not {} v || !(Math.Abs(v.Y-y)<=halfHeight &&
                Math.Pow(v.X-x,2)+Math.Pow(v.Z-z,2)<=radius*radius))
                return Refuse(name,questId,reason);
            p.Credited ??= [];
            if (!p.Credited.Add(levelRow)) return Refuse(name,questId,"already-credited");
            return new QuestOutcome(name,questId,true,null,QuestRules.View(questId,p),false,false,null,[],p.Slot);
        }
        if (atSeq.FirstOrDefault(r => r.EventType == QuestRangeTable.WithinRange && r.ServerEffect == "set-counter" && r.Counter is not null) is not { Counter: { } counter } row)
            return Refuse(name, questId, "no-server-effect");
        if (q.Step(p.Seq) is { } st && (st.Kills.Any(k => k.Counter == counter) || (st.TodoCounter == counter && st.Qty > 1)))
            return Refuse(name, questId, "counter-in-use");
        if (p.Counters.GetValueOrDefault(counter) >= row.Threshold) return Refuse(name, questId, "already-credited");
        p.Counters[counter] = row.Threshold;
        return new QuestOutcome(name, questId, true, null, QuestRules.View(questId, p), false, false, null, [], p.Slot);
    });
}
