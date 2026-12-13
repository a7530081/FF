// E27 quest-battle engineering checks (OF_QUEST_BATTLE=instance, default off): QuestBattleInstanceHost.cs through StationTrial.BattleEnter and the
// QuestHost op, on a RunService with the four quest-battle quests installed from definitions-e25d.json into a tmp catalog (none of them is in
// playable.json). The world is a fake port (records the battle the host would start). Nothing here was run in the original client.
using System.Text.Json;
using System.Text.Json.Nodes;
using Reimagined.OriginalFront;
using Reimagined.Runs;

static class QuestBattleInstanceChecks
{
    public static (int Passed, int Total) Run(string project, string tmpRoot)
    {
        var failed = 0; var total = 0;
        void Check(string name, Action body)
        {
            total++;
            try { body(); Console.WriteLine("PASS qb-instance " + name); }
            catch (Exception e) { failed++; Console.WriteLine("FAIL qb-instance " + name + ": " + e.Message); }
        }
        void True(bool c, string what = "condition") { if (!c) throw new Exception("expected true: " + what); }
        // E28 build-2: the four battles are bound at data level; the checks of the unbound gate run with OF_QB_BIND=strict
        void Strict(Action a) { var k = Environment.GetEnvironmentVariable("OF_QB_BIND"); Environment.SetEnvironmentVariable("OF_QB_BIND", "strict"); try { a(); } finally { Environment.SetEnvironmentVariable("OF_QB_BIND", k); } }
        void Eq<T>(T expected, T actual, string what = "") { if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"{what} expected {expected} got {actual}"); }

        var qbDir = Path.Combine(project, "data/original-client/quest-battles");
        var table = QuestBattleInstanceDef.Load(Path.Combine(qbDir, "instance-bindings.json"));
        var ids = new[] { 66086, 65856, 65665, 66005 };
        // tmp catalog: playable.json + the four definitions (gates dropped, no test grant), the E26-testplay trial shape
        var dir = Path.Combine(tmpRoot, "qb-instance-" + Guid.NewGuid().ToString("N")); Directory.CreateDirectory(dir);
        var playable = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/quests/playable.json")))!.AsObject();
        var defs = JsonNode.Parse(File.ReadAllBytes(Path.Combine(project, "data/original-client/quests/definitions-e25d.json")))!["quests"]!.AsArray();
        var registered = playable["quests"]!.AsArray().Select(x => (int)x!["questId"]!).ToHashSet();
        foreach (var id in ids)
        {
            if (registered.Contains(id)) continue;     // E28 build-2: 66086 is in playable.json now (gap-data-1 definition, same steps)
            var q = defs.First(x => (int)x!["questId"]! == id)!.DeepClone().AsObject();
            q.Remove("gates"); q["needsTestGrant"] = new JsonArray(); q["order"] = -1; q["prerequisitesInList"] = false;
            playable["quests"]!.AsArray().Add(q);
        }
        var catalogPath = Path.Combine(dir, "playable.json");
        File.WriteAllText(catalogPath, playable.ToJsonString());
        var quests = QuestCatalog.Load(catalogPath);
        var cat = ItemCatalog.Load(Path.Combine(project, "data/original-client/items/items.json"));
        var starters = StarterData.Load(project);
        var shops = ShopCatalog.Load(Path.Combine(project, "data/original-client/items/shops.json"), Path.Combine(project, "data/original-client/items/items.json"));
        var skills = JobData.LoadManifest(Path.Combine(project, "data/jobs"));
        var seq = 0;
        Operation Op() => new("qbi-" + ++seq, "owner", "character");
        RunService Fresh(int questId)
        {
            var s = new RunService(skills, Path.Combine(dir, "careers-" + Guid.NewGuid().ToString("N") + ".json"));
            s.AttachItems(cat, starters); s.AttachQuests(quests, shops); s.CreateCharacter(Op(), "MRD");
            s.GrantCareerExperience(Op(), "MRD", Enumerable.Range(1, 19).Sum(RunService.CareerExperienceToNext));
            var q = quests.Find(questId)!;
            if (q.Previous.Count > 0) s.QuestGrant(Op(), q.Previous.ToArray());
            True(s.QuestAccept(Op(), questId, q.IssuerNpc).Accepted, $"accept {questId}");
            var d = table[questId];
            for (var guard = 0; guard < 12 && SeqOf(s, questId) != d.PromptSeq; guard++)
                foreach (var n in q.Step(SeqOf(s, questId))!.TargetNpcs) s.QuestTalk(Op(), questId, n);
            Eq(d.PromptSeq, SeqOf(s, questId), $"{questId} at the prompt step");
            return s;
        }
        int SeqOf(RunService s, int quest) => s.GetQuestSnapshot(Op()).Active.FirstOrDefault(e => e.Quest == quest)?.Seq ?? -1;
        string Log(RunService s) => JsonSerializer.Serialize(s.GetQuestSnapshot(Op()));
        JsonObject J(object o) => JsonNode.Parse(JsonSerializer.Serialize(o))!.AsObject();

        (QuestHost Host, QuestBattleInstanceHost Qb, List<string> Said, List<(QuestBattleInstanceDef Def, StoryQuestBattle Story, bool Companions)> World) Make(
            RunService s, string wire = "noenemies", bool duty = true, IReadOnlyDictionary<int, QuestBattleInstanceDef>? tbl = null)
        {
            var said = new List<string>(); var world = new List<(QuestBattleInstanceDef, StoryQuestBattle, bool)>();
            var host = new QuestHost(s, _ => Op(), said.Add, _ => { });
            var sw = StationTrial.Parse(null, "instance", wire);
            var qb = new QuestBattleInstanceHost(tbl ?? table, quests, s, _ => Op(), said.Add, QuestBattleInstanceHost.ParseTokens(sw.QbWire))
            {
                DutyOn = () => duty,
                EnterWorld = (d, story, comp) => { world.Add((d, story, comp)); return (null, new QuestBattleSpot(d.HostTerritoryId, 1, 2, 3, 0.5)); }
            };
            var station = new StationTrial(sw, quests, s, _ => Op(), said.Add) { Instance = qb };
            host.StationBattleEnter = station.BattleEnter; host.StationBattleCheck = station.BattleCheck;   // E28: + battle-check
            return (host, qb, said, world);
        }
        JsonObject Enter(QuestHost h, int quest, int qbId, int npc, int eobj = 0) =>
            J(h.Handle(JsonNode.Parse($"{{\"type\":\"quest-op\",\"ctx\":9,\"op\":\"battle-enter\",\"questId\":{quest},\"questBattleId\":{qbId},\"npc\":{npc},\"eobj\":{eobj},\"instance\":0}}")!.AsObject())!);

        Check("instance_mode_is_parsed_and_the_other_modes_keep_their_record", () =>
        {
            Eq("instance", StationTrial.Parse(null, " Instance ").BattleMode, "instance named");
            Eq("", StationTrial.Parse(null, "prompt", "names=candidate").QbWire, "OF_QB_WIRE ignored outside instance mode");
            True(StationTrial.Parse(null, "aid-win", "noenemies") == new StationTrial.Switches(false, "aid-win"), "aid-win record unchanged");
            Eq("names=candidate,noenemies", StationTrial.Parse(null, "instance", " NoEnemies ,names=candidate").QbWire, "tokens sorted, lower case");
            Eq("OF_QUEST_BATTLE=instance, OF_QB_WIRE=noenemies", StationTrial.Parse(null, "instance", "noenemies").Describe(), "describe");
            True(StationTrial.Parse(null, "1").BattleMode is null, "1 stays off");
        });

        Check("binding_table_matches_the_sheets_summary_of_the_spec_and_every_enemy_is_bound_at_data_level", () =>
        {
            Eq(4, table.Count, "four battles");
            var want = new Dictionary<int, (int Qb, int Terr, int Cfc, int Sync, int Host, int Prompt, int Battle, long Pop)>
            {
                [66086] = (37, 270, 335, 8, 141, 1, 2, 0), [65856] = (18, 248, 312, 13, 141, 4, 5, 0), [65665] = (15, 225, 297, 13, 148, 3, 4, 0), [66005] = (29, 272, 333, 13, 134, 4, 5, 0)
            };
            foreach (var (q, w) in want)
            {
                var d = table[q];
                Eq((w.Qb, w.Terr, w.Cfc, w.Sync, w.Host, w.Prompt, w.Battle), (d.QuestBattleId, d.TerritoryTypeId, d.Cfc, d.LevelSync, d.HostTerritoryId, d.PromptSeq, d.BattleSeq), $"{q} row");
                Eq(30, d.TimeLimitMin, $"{q} time limit");
                // E28 build-2: every enemy is bound at data level (blk-qb-enemies), the candidate kept; OF_QB_BIND=strict counts none as bound
                True(d.AllBound && d.Enemies.All(e => e.Status == "bound" && e.BindingLevel == "data" && e.BNpcNameId == e.CandidateId && e.Name == e.CandidateName),
                    $"{q}: every enemy bound at data level, equal to its candidate");
                var file = QuestBattleDef.Load(Path.Combine(qbDir, d.QuestBattleId + ".json"));
                Eq(file.TerritoryTypeId, d.TerritoryTypeId, $"{q} territory = quest-battles file");
                Eq(file.LevelSync, d.LevelSync, $"{q} level sync = quest-battles file sheet");
                True(file.Waves.SelectMany(x => x).All(e => d.Enemies.Any(b => b.Param == e.Param)), $"{q} every wave member has a binding row");
            }
            Eq(7, table[66086].Enemies.Count, "QB37 seven placements");
            True(table[66086].Enemies.Single(e => e.Boss).CandidateName == "布蘭伽", "QB37 boss candidate name read from the TC sheet");
            True(new[] { 65856, 65665, 66005 }.All(q => table[q].Enemies.Single().CandidateId == 30), "QB15/18/29 candidate 30 (750 kept as an alternative)");
            Eq((198.145, 14.24, 538.12), (table[66086].StartX, table[66086].StartY, table[66086].StartZ), "QB37 start = PopRange 4077155");
        });

        Check("refusals_leave_the_quest_log_byte_identical", () =>
        {
            var s = Fresh(66086); var before = Log(s);
            Eq("quest-battle-needs-duty", (string)Enter(Make(s, duty: false).Host, 66086, 37, 0, 2001853)["reason"]!, "OF_DUTY off");
            var (host, qb, _, world) = Make(s, wire: "");
            Strict(() => Eq("quest-battle-enemies-unbound", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "binding gate without a test token (OF_QB_BIND=strict)"));
            (host, qb, _, world) = Make(s);
            Eq("wrong-battle", (string)Enter(host, 66086, 18, 0, 2001853)["reason"]!, "another battle");
            Eq("prompt-actor-unconfirmed", (string)Enter(host, 66086, 37, 1000740)["reason"]!, "actor not among the candidates");
            qb.Busy = () => true; Eq("quest-battle-busy", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "busy"); qb.Busy = () => false;
            qb.InOpening = () => true; Eq("opening-territory", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "opening"); qb.InOpening = () => false;
            var saved = qb.EnterWorld; qb.EnterWorld = (_, _, _) => ("quest-battle-start-failed", new QuestBattleSpot(0, 0, 0, 0, 0));
            Eq("quest-battle-start-failed", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "world refusal passed on"); qb.EnterWorld = saved;
            Eq("not-active", (string)Enter(host, 65856, 18, 1002955)["reason"]!, "not active");
            Eq(0, world.Count, "no world entry"); True(qb.Current is null && qb.TakePendingEnter() is null, "no battle, no zone-in");
            Eq(before, Log(s), "quest log byte-identical");
        });

        Check("noenemies_entry_changes_nothing_and_asks_the_front_for_the_instanced_zone_in", () =>
        {
            var s = Fresh(66086); var before = Log(s);
            var (host, qb, said, world) = Make(s);
            var r = Enter(host, 66086, 37, 0, 2001853);
            True((bool)r["accepted"]! && (string)r["reason"]! == "enter-instance" && r["entry"] is null, "accepted, no entry (no UpdateQuest)");
            Eq(before, Log(s), "seq=late: the quest log is unchanged by the Yes");
            var z = J(qb.TakePendingEnter()!);
            Eq(("quest-battle-enter", 270, 335, 8, 1800, 0x8006, "none"), ((string)z["type"]!, (int)z["territory"]!, (int)z["cfc"]!, (int)z["levelSync"]!, (int)z["timeLimitS"]!,
                (int)z["handlerKind"]!, (string)z["enemies"]!), "zone-in request");
            True(qb.TakePendingEnter() is null, "taken once");
            Eq(1, world.Count, "one world entry"); True(world[0].Story.Enemies.Count == 0 && world[0].Story.Waves.Count == 0 && !world[0].Companions, "no enemy, no wave, solo");
            True(said.Any(l => l.Contains("prompt Yes by eobj 2001853")), "the prompt actor is logged (L-1)");
            Eq("quest-battle-busy", (string)Enter(host, 66086, 37, 0, 2001853)["reason"]!, "a second entry while one runs");
            Eq(null, qb.Due(), "no time-out at t=0");
            qb.TimeLimitOverrideS = 60; qb.Now = () => 60; Eq("timeout", qb.Due(), "owner test limit");
        });

        Check("loss_timeout_abandon_leave_the_prompt_reofferable", () =>
        {
            foreach (var outcome in new[] { "lost", "timeout", "abandoned", "stalemate" })
            {
                var s = Fresh(66086); var before = Log(s);
                var (host, qb, _, _) = Make(s);
                True((bool)Enter(host, 66086, 37, 0, 2001853)["accepted"]!, "enter");
                var r = qb.Result(outcome)!.Value;
                Eq(0, r.Quest.Count, $"{outcome}: no quest answer");
                Eq(outcome == "abandoned" ? "abandoned" : "lost", (string)J(r.State)["phase"]!, $"{outcome}: state phase");
                True(qb.Result("won") is null, "a second result is ignored");
                var end = J(qb.Return()!);
                Eq(("duty-result", outcome == "abandoned" ? "abandon" : "leave", "return", "quest-battle", outcome, 141), ((string)end["type"]!, (string)end["op"]!, (string)end["action"]!,
                    (string)end["kind"]!, (string)end["outcome"]!, (int)end["returnTerritory"]!), $"{outcome}: duty envelope return");
                Eq(before, Log(s), $"{outcome}: quest log byte-identical");
                True((bool)Enter(host, 66086, 37, 0, 2001853)["accepted"]!, $"{outcome}: the prompt is offered again");
            }
        });

        Check("a_win_applies_prompt_step_then_battle_result_in_one_sequence", () =>
        {
            foreach (var (quest, qbId, npc, eobj, after) in new[] { (66086, 37, 0, 2001853, 255), (65665, 15, 1000740, 0, 5), (66005, 29, 1002647, 0, 6) })
            {
                var s = Fresh(quest);
                var (host, qb, said, _) = Make(s);
                True((bool)Enter(host, quest, qbId, npc, eobj)["accepted"]!, $"{quest} enter");
                var r = qb.Result("won")!.Value;
                True(r.Quest.Count == 2 && r.Quest.All(o => o.Accepted), $"{quest}: prompt step + battle result accepted ({string.Join(",", r.Quest.Select(o => o.Op + ":" + o.Reason))})");
                Eq(after, SeqOf(s, quest) == -1 ? 255 : SeqOf(s, quest), $"{quest} sequence after the win");
                Eq("won", (string)J(r.State)["phase"]!, "phase");
                True(J(QuestHost.ResultMessage(0, r.Quest[^1]))["entry"] is not null, "the answer carries the entry for UpdateQuest");
                if (eobj > 0) True(said.Any(l => l.Contains("INFERRED")), "object prompt on a talk step: the fallback is labelled");
            }
        });

        Check("names_candidate_spawns_the_adapted_waves_with_tc_names_and_logs_each_unbound_enemy", () => Strict(() =>
        {
            var s = Fresh(66086);
            var (host, qb, said, world) = Make(s, wire: "names=candidate");
            qb.WavesOf = id => QuestBattleInstanceHost.FileWaves(qbDir, id);
            True((bool)Enter(host, 66086, 37, 0, 2001853)["accepted"]!, "enter");
            var story = world.Single().Story;
            Eq("2,4,1", string.Join(",", story.Waves.Select(w => w.Members.Count)), "waves of the project proposal (改編)");
            Eq(7, story.Enemies.Count, "seven enemies");
            True(story.Enemies.All(e => e.NameStatus.Contains("unbound")), "name status says unbound");
            Eq("布蘭伽", story.Enemies.Single(e => e.Boss).DisplayName, "boss TC name");
            Eq("INIT_POP_BOSS", story.WinParams.Single(), "win = the boss wave");
            Eq(7, said.Count(l => l.StartsWith("QB NAME UNBOUND (candidate)", StringComparison.Ordinal)), "one unbound marker per enemy");
            Eq("candidate", (string)J(qb.TakePendingEnter()!)["enemies"]!, "the front is told");
        }));

        Check("seq_early_is_an_ab_token_that_passes_the_prompt_at_entry", () =>
        {
            var s = Fresh(65665);
            var (host, qb, _, _) = Make(s, wire: "noenemies,seq=early");
            var r = Enter(host, 65665, 15, 1000740);
            True((bool)r["accepted"]! && r["entry"] is not null, "accepted with the prompt step's entry");
            Eq(4, SeqOf(s, 65665), "seq=early: on the battle step during the battle");
            var won = qb.Result("won")!.Value;
            Eq(1, won.Quest.Count, "only the battle result is left");
            Eq(5, SeqOf(s, 65665), "after the win");
        });

        JsonObject CheckOp(QuestHost h, int quest, int qbId, int npc, int eobj = 0) =>
            J(h.Handle(JsonNode.Parse($"{{\"type\":\"quest-op\",\"ctx\":9,\"op\":\"battle-check\",\"questId\":{quest},\"questBattleId\":{qbId},\"npc\":{npc},\"eobj\":{eobj},\"instance\":0,\"kind\":10}}")!.AsObject())!);

        Check("e28_battle_check_mirrors_every_enter_refusal_and_changes_nothing", () =>
        {
            var s = Fresh(66086); var before = Log(s);
            Eq("quest-battle-needs-duty", (string)CheckOp(Make(s, duty: false).Host, 66086, 37, 0, 2001853)["reason"]!, "OF_DUTY off");
            var (host, qb, said, world) = Make(s, wire: "");
            Strict(() => Eq("quest-battle-enemies-unbound", (string)CheckOp(host, 66086, 37, 0, 2001853)["reason"]!, "binding gate without a test token (OF_QB_BIND=strict)"));
            (host, qb, said, world) = Make(s);
            Eq("wrong-battle", (string)CheckOp(host, 66086, 18, 0, 2001853)["reason"]!, "another battle");
            Eq("prompt-actor-unconfirmed", (string)CheckOp(host, 66086, 37, 1000740)["reason"]!, "actor not among the candidates");
            qb.Busy = () => true; Eq("quest-battle-busy", (string)CheckOp(host, 66086, 37, 0, 2001853)["reason"]!, "busy"); qb.Busy = () => false;
            qb.InOpening = () => true; Eq("opening-territory", (string)CheckOp(host, 66086, 37, 0, 2001853)["reason"]!, "opening"); qb.InOpening = () => false;
            var ok = CheckOp(host, 66086, 37, 0, 2001853);
            True((bool)ok["accepted"]! && ok["reason"] is null && ok["entry"] is null && (string)ok["op"]! == "battle-check", "accepted: " + ok.ToJsonString());
            Eq(0, world.Count, "no world entry"); True(qb.Current is null && qb.TakePendingEnter() is null, "no battle, no zone-in");
            Eq(before, Log(s), "quest log byte-identical");
            True((bool)Enter(host, 66086, 37, 0, 2001853)["accepted"]!, "the enter after an accepted check is accepted");
            Eq("quest-battle-busy", (string)CheckOp(host, 66086, 37, 0, 2001853)["reason"]!, "a check while the battle runs");
        });

        Check("e28_prompt_passable_s1_and_waive_false_s7", () =>
        {
            QuestStepDef St(string type, params int[] npcs) => new(1, type, npcs, []);
            True(QuestBattleInstanceHost.PromptPassable(St("talk", 5), 5, 0) && QuestBattleInstanceHost.PromptPassable(St("talk", 5), 0, 2001853)
                && QuestBattleInstanceHost.PromptPassable(St("interact-eobj"), 0, 2001853), "talk by NPC or object, interact-eobj by object");
            True(!QuestBattleInstanceHost.PromptPassable(St("interact-eobj"), 5, 0) && !QuestBattleInstanceHost.PromptPassable(St("kill"), 5, 2001853)
                && !QuestBattleInstanceHost.PromptPassable(St("talk"), 0, 0), "anything else is refused before the battle (S1)");
            var host = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/QuestBattleInstanceHost.cs"));
            True(host.Contains("return (\"prompt-step-not-passable\", null, \"\")"), "S1: Gate refuses an unpassable prompt step");
            // A closed entry must refuse both direct operations, even for a character already at the prompt.
            var disabled = table.ToDictionary(x=>x.Key,x=>x.Value);
            disabled[66086] = table[66086] with { Waive = false };
            var pending = Fresh(66086);
            var previous = Log(pending);
            foreach (var wire in new[]{"", "names=candidate", "noenemies"})
            {
                var (front, instance, _, world) = Make(pending,wire,tbl:disabled);
                var ask = J(front.Handle(new JsonObject { ["type"]="quest-op",["ctx"]=5L,["op"]="battle-check",
                    ["questId"]=66086,["questBattleId"]=37,["npc"]=1003996,["kind"]=10 })!);
                Eq("quest-battle-disabled",(string)ask["reason"]!,"check refused");
                Eq("quest-battle-disabled",(string)Enter(front,66086,37,1003996)["reason"]!,"entry refused");
                True(world.Count==0 && instance.TakePendingEnter()==null && Log(pending)==previous,"no entry or mutation");
            }
            // S7: waive:false read by both loaders; never served even with the candidate test token
            var raw = JsonNode.Parse(File.ReadAllBytes(Path.Combine(qbDir, "instance-bindings.json")))!.AsObject();
            foreach (var b in raw["battles"]!.AsArray()) if ((int)b!["questId"]! == 65856) b["waive"] = false;
            var tmp = Path.Combine(dir, "bindings-waive.json"); File.WriteAllText(tmp, raw.ToJsonString());
            var t2 = QuestBattleInstanceDef.Load(tmp);
            True(!t2[65856].Waive && t2[66086].Waive && t2[66086].RequestKind == 10, "Def.Load: waive / requestKind defaults");
            var keep = new[] { "OF_QB_PROMPT", "OF_QUEST_BATTLE", "OF_DUTY", "OF_QB_WIRE" }.ToDictionary(k => k, Environment.GetEnvironmentVariable);
            try
            {
                var bt = QuestBattlePrompt.BattleTable.Load(tmp);
                foreach (var k in keep.Keys) Environment.SetEnvironmentVariable(k, null);
                True(!QuestBattlePrompt.On && bt.ServedQuests().Count == 0 && !QuestCatalog.Served("quest-battle"), "switches off: nothing served");
                Environment.SetEnvironmentVariable("OF_QB_PROMPT", "1"); Environment.SetEnvironmentVariable("OF_QUEST_BATTLE", "instance"); Environment.SetEnvironmentVariable("OF_DUTY", "1");
                True(QuestBattlePrompt.On && QuestCatalog.Served("quest-battle"), "the three switches: the token is served");
                Eq(string.Join(",", table.Where(kv => kv.Value.AllBound).Select(kv => kv.Key).Where(q => q != 65856).Order()), string.Join(",", bt.ServedQuests()), "served = all-bound battles");
                Environment.SetEnvironmentVariable("OF_QB_WIRE", "names=candidate");
                True(bt.Served(66086) && !bt.Served(65856), "names=candidate: candidates pass, waive:false never");
                var real = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
                Eq(table.Count, real.Battles.ByQuest.Count, "the catalog loads instance-bindings.json next to playable.json");
            }
            finally { foreach (var (k, v) in keep) Environment.SetEnvironmentVariable(k, v); }
        });

        Check("e28_s1_a_won_battle_whose_prompt_step_is_refused_reports_lost_and_changes_nothing", () =>
        {
            // a binding whose prompt actor list names an NPC that is not the talk step's target (data changed between entry and win)
            var raw = JsonNode.Parse(File.ReadAllBytes(Path.Combine(qbDir, "instance-bindings.json")))!.AsObject();
            foreach (var b in raw["battles"]!.AsArray())
                if ((int)b!["questId"]! == 65665) b["promptActors"]!.AsArray().Add(JsonNode.Parse("{\"kind\":\"npc\",\"id\":999}"));
            var tmp = Path.Combine(dir, "bindings-s1.json"); File.WriteAllText(tmp, raw.ToJsonString());
            var t1 = QuestBattleInstanceDef.Load(tmp);
            var s = Fresh(65665); var before = Log(s);
            var (host, qb, said, _) = Make(s, tbl: t1);
            True((bool)Enter(host, 65665, 15, 999)["accepted"]!, "enter by the listed actor 999");
            var r = qb.Result("won")!.Value;
            var st = J(r.State);
            Eq(("lost", "prompt-step-refused"), ((string)st["phase"]!, (string)st["outcome"]!), "state phase / outcome");
            Eq(0, r.Quest.Count, "no quest answer (no UpdateQuest over an unchanged log)");
            Eq(before, Log(s), "quest log byte-identical");
            True(said.Any(l => l.Contains("prompt-step-refused")), "the host says why");
            var end = J(qb.Return()!);
            Eq("lost", (string)end["outcome"]!, "the duty envelope does not report won");
            True((bool)Enter(host, 65665, 15, 1000740)["accepted"]!, "the prompt is offered again");
        });

        Check("e28_66086_walks_accept_prompt_check_win_report_on_the_real_catalog_under_the_play_trial_switches", () =>
        {
            var keys = new[] { "OF_QB_PROMPT", "OF_QUEST_BATTLE", "OF_DUTY", "OF_QB_WIRE", "OF_QB_BIND" };
            var keep = keys.ToDictionary(k => k, Environment.GetEnvironmentVariable);
            try
            {
                foreach (var k in keys) Environment.SetEnvironmentVariable(k, null);
                var real = QuestCatalog.Load(Path.Combine(project, "data/original-client/quests/playable.json"));
                var q = real.Find(66086)!;
                True(q.Name == "大霸王樹下" && q.Capabilities.SequenceEqual(["cutscene", "quest-battle"]), "66086 registered");
                True(!real.ServedFor(q, "quest-battle"), "switches off: quest-battle closed for 66086");
                Environment.SetEnvironmentVariable("OF_QB_PROMPT", "1"); Environment.SetEnvironmentVariable("OF_QUEST_BATTLE", "instance"); Environment.SetEnvironmentVariable("OF_DUTY", "1");
                True(real.ServedFor(q, "quest-battle") && real.Battles.ServedQuests().SequenceEqual([65665, 66005, 66086]), "Play-Trial switches: QB37 served (data-level bound); 65856 waive:false");
                True(!real.Reachable(66086), "still not Reachable from a new character: its previous quest 66207 is not registered (hand-over-multi)");
                True(real.Battles.ServedQuests().SequenceEqual(new[] { 65665, 66005, 66086 }),
                     $"front/host parity: the served battle quests are the ones test_qb_prompt.py section 14 asserts for qb_prompt.served_quests() ({string.Join(",", real.Battles.ServedQuests())})");
                var reachOn = real.Quests.Keys.Where(real.Reachable).Order().ToArray();
                Environment.SetEnvironmentVariable("OF_QB_PROMPT", null);
                var reachOff = real.Quests.Keys.Where(real.Reachable).Order().ToArray();
                Environment.SetEnvironmentVariable("OF_QB_PROMPT", "1");
                True(reachOn.SequenceEqual(reachOff), $"the Reachable set (skill lock input) is the same with and without the switches ({reachOn.Length} quests)");
                Environment.SetEnvironmentVariable("OF_QB_BIND", "strict");
                True(!real.ServedFor(q, "quest-battle"), "OF_QB_BIND=strict closes it again"); Environment.SetEnvironmentVariable("OF_QB_BIND", null);
                var t = QuestBattleInstanceDef.Load(Path.Combine(qbDir, "instance-bindings.json"));
                True(t[66086].AllBound && !t[65856].Waive, "QB37 all bound at data level; QB18 waive false");
                var s = new RunService(skills, Path.Combine(dir, "careers-trial-" + Guid.NewGuid().ToString("N") + ".json"));
                s.AttachItems(cat, starters); s.AttachQuests(real, shops); s.CreateCharacter(Op(), "MRD");
                s.GrantCareerExperience(Op(), "MRD", Enumerable.Range(1, 3).Sum(RunService.CareerExperienceToNext));
                s.QuestGrant(Op(), [66207]);
                var said = new List<string>(); var world = new List<(QuestBattleInstanceDef, StoryQuestBattle, bool)>();
                var host = new QuestHost(s, _ => Op(), said.Add, _ => { });
                var sw = StationTrial.Parse(null, "instance", "");
                var qb = new QuestBattleInstanceHost(t, real, s, _ => Op(), said.Add, QuestBattleInstanceHost.ParseTokens(sw.QbWire))
                {
                    DutyOn = () => true,
                    EnterWorld = (d, story, comp) => { world.Add((d, story, comp)); return (null, new QuestBattleSpot(d.HostTerritoryId, 1, 2, 3, 0.5)); }
                };
                var station = new StationTrial(sw, real, s, _ => Op(), said.Add) { Instance = qb };
                host.StationBattleEnter = station.BattleEnter; host.StationBattleCheck = station.BattleCheck;
                JsonObject Op2(string op, string extra) => J(host.Handle(JsonNode.Parse($"{{\"type\":\"quest-op\",\"ctx\":5,\"op\":\"{op}\",\"questId\":66086{extra}}}")!.AsObject())!);
                True((bool)Op2("accept", ",\"npc\":1003995")["accepted"]!, "accept from 帕帕夏恩");
                Eq(1, SeqOf(s, 66086), "seq 1 (the prompt step)");
                var before = Log(s);
                var ck = Op2("battle-check", ",\"questBattleId\":37,\"npc\":1003996,\"eobj\":0,\"instance\":0,\"kind\":10");
                True((bool)ck["accepted"]! && Log(s) == before, "battle-check accepted, nothing changed: " + ck.ToJsonString());
                var en = Op2("battle-enter", ",\"questBattleId\":37,\"npc\":1003996,\"eobj\":0,\"instance\":0");
                True((bool)en["accepted"]! && (string)en["reason"]! == "enter-instance", "enter: " + en.ToJsonString());
                var z = J(qb.TakePendingEnter()!);
                Eq(("bound", 270, 335), ((string)z["enemies"]!, (int)z["territory"]!, (int)z["cfc"]!), "zone-in with bound enemies, no test token");
                var story = world.Single().Item2;
                Eq("布蘭伽", story.Enemies.Single(e => e.Boss).DisplayName, "boss name = TC BNpcName 945");
                True(story.Enemies.Where(e => !e.Boss).All(e => e.DisplayName == "布蘭伽的隨從") && story.Enemies.All(e => e.NameStatus.StartsWith("bound (data level", StringComparison.Ordinal)), "the other six = 布蘭伽的隨從, labelled data level");
                var won = qb.Result("won")!.Value;
                True(won.Quest.Count == 2 && won.Quest.All(o => o.Accepted), "prompt step + battle result: " + string.Join(",", won.Quest.Select(o => o.Op + ":" + o.Reason)));
                Eq(255, SeqOf(s, 66086), "report step after the win");
                var done = Op2("complete", ",\"npc\":1003995,\"choice\":0");
                True((bool)done["accepted"]! && s.GetQuestSnapshot(Op()).Completed.Contains(66086), "report to 帕帕夏恩 completes the quest: " + done.ToJsonString());
            }
            finally { foreach (var (k, v) in keep) Environment.SetEnvironmentVariable(k, v); }
        });

        Check("program_wiring_is_behind_the_instance_mode", () =>
        {
            var program = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/Program.cs"));
            True(program.Contains("if (StationSwitches.BattleMode == StationTrial.BattleInstance) qbInstance = QuestBattleInstanceAttach(project);"), "host only in instance mode");
            True(program.Contains("if (qbInstance?.TakePendingEnter() is { } qbEnter)"), "zone-in request after the quest-result");
            True(program.Contains("if (qbInstance is not null) QuestBattleInstanceTick();"), "tick only with the host");
            True(program.Contains("case \"quest-battle-op\" when qbInstance is not null:"), "front op only with the host");
            var station = File.ReadAllText(Path.Combine(project, "src/Reimagined.OriginalFront/StationTrial.cs"));
            True(station.Contains("if (mode == BattleInstance)"), "BattleEnter delegates in instance mode only");
            True(program.Contains("questHost.StationBattleCheck = station.BattleCheck;"), "E28: battle-check wired with battle-enter");
            var s3 = program.IndexOf("Career.TownLocation is not { } before) return (\"quest-battle-no-launch\", none);", StringComparison.Ordinal);
            True(s3 > 0 && s3 < program.IndexOf("fields.Leave(CharacterId, \"quest-battle\", tick);", StringComparison.Ordinal), "E28 S3: the launch check comes before the field is left");
        });

        Console.WriteLine($"QB INSTANCE CHECKS {total - failed}/{total}");
        return (total - failed, total);
    }
}
