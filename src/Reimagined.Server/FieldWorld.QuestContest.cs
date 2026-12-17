using System.Numerics;
using Reimagined.Combat;
using Reimagined.Runs;
using Judge = Reimagined.Runs.QuestBattle59Adjudicator;

namespace Reimagined.Server;

public sealed partial class FieldWorlds
{
    // Open only to the local rules host, after Runs has admitted this exact character and quest stage.
    // No client-supplied outcome, target, timer or hit can enter the judge.
    internal void StartQuestContest(Career career, StoryQuestBattle def, TerritoryMap host,
        TownLocation launch, long tick, QuestContest.Attempt attempt)
    {
        if (!runs.QuestContestReady || attempt is not { Active: true } ||
            attempt.Owner != career.OwnerId || attempt.Character != career.CharacterId ||
            launch.TerritoryId != QuestContest.From ||
            !QuestContest.AtKeeper(new((float)launch.X, (float)launch.Y, (float)launch.Z)) ||
            host is not { TerritoryId: QuestContest.From, BgName: "s1f2", Kind: "field" } ||
            LevelSync.GetValueOrDefault(QuestContest.Arena) != 34 || !ContestRun.TryCreate(def, attempt, out var contest))
            throw new RuleException("quest-contest-unavailable", "Invalid contest admission, arena or placements.");
        var roles = new StationaryRoles(def.Enemies.Select(e => (def, e, true)));
        StartQuestBattleWithStationaryObjectives(career, def, host, launch, tick, false, roles);
        sessions[career.CharacterId].Battle!.Contest = contest;
    }

    /// <summary>Transfer custody before Leave. The host must still verify arrival or cancel the attempt.</summary>
    internal QuestContest.Victory? TakeQuestContestVictory(string characterId)
    {
        if (!sessions.TryGetValue(characterId, out var s) ||
            s.Battle is not { Outcome: "won", Contest: { } race } ||
            race.Victory is not { Attempt.Active: true } proof || proof.Attempt.Owner != s.Owner ||
            proof.Attempt.Character != characterId || !ReferenceEquals(proof.Attempt, race.Attempt)) return null;
        race.Transferred = true;
        race.Victory = null;
        return proof;
    }

    private sealed class ContestRun
    {
        // Local approximation. A first report at 15 seconds remaining is not an observed full fuse.
        // See work/codex/integration/route-qb59/adjudication/world for timing sources and open questions.
        private const int FuseTicks = 30 * CombatWorld.TicksPerSecond;
        private const string Rival = "INIT_POP_1_KAI_01", Large = "INIT_POP_1_ROC_01",
            Small = "INIT_POP_1_ROC_02", Bomb = "INIT_POP_2_BOM_01";
        private readonly Judge.Roster roster;
        private readonly Judge judge;
        private readonly List<CombatEvent> events = [];
        private readonly EnemyAttackDefinition strike;
        private readonly int strikeDelay;
        private Judge.Frame? frame;
        private Judge.Ticket? ticket;
        private Judge.Countdown countdown;
        private long cursor;
        private bool duplicate;
        internal readonly QuestContest.Attempt Attempt;
        internal QuestContest.Victory? Victory;
        internal bool Transferred;

        private ContestRun(QuestContest.Attempt attempt, Judge.Roster roster, int level)
        {
            Attempt = attempt;
            this.roster = roster;
            judge = new Judge(() => frame);
            strike = FieldMonsterRules.OriginalFrontStrike(level);
            strikeDelay = (int)Math.Round((strike.TelegraphSeconds + strike.RecoverySeconds) * CombatWorld.TicksPerSecond);
        }

        internal static bool TryCreate(StoryQuestBattle def, QuestContest.Attempt attempt, out ContestRun? race)
        {
            race = null;
            if (def is not { QuestId: QuestContest.Quest, QuestBattleId: QuestContest.Battle,
                TerritoryTypeId: QuestContest.Arena, Level: 30, Allies.Count: 0, Enemies.Count: 4,
                WinParams: ["NO_ORDINARY_VICTORY"],
                Waves: [{ Wave: 1, Members.Count: 3 } first, { Wave: 2, Members: [Bomb] }] } ||
                !first.Members.ToHashSet(StringComparer.Ordinal).SetEquals([Rival, Large, Small]) ||
                !(Vector3.DistanceSquared(new((float)def.StartX, (float)def.StartY, (float)def.StartZ),
                    new(703.811f, 65.783f, -291.175f)) <= .001f * .001f)) return false;
            // Entity ids are local to one ticket and placement. A fresh world allocates each slot once
            // with generation zero. Offset by one as the adjudicator reserves the zero generation.
            Judge.Site Site(string param)
            {
                var e = def.Enemies.FirstOrDefault(x => x.Param == param);
                if (e is not { LevelId: > 0 and <= int.MaxValue, Boss: false } || e.Wave != (param == Bomb ? 2 : 1))
                    return default;
                return new(new((ulong)e.LevelId, 1), (int)e.LevelId, e.BNpcBaseId, e.BNpcNameId,
                    new((float)e.X, (float)e.Y, (float)e.Z));
            }
            var roster = new Judge.Roster(new(ulong.MaxValue, 1), Site(Rival), Site(Large), Site(Small), Site(Bomb));
            if (!roster.Valid()) return false;
            race = new(attempt, roster, def.Level);
            return true;
        }

        internal void Cancel()
        {
            if (Transferred) return;
            Victory = null;
            if (!duplicate) Attempt.Cancel();
            ticket?.Revoke();
        }

        // The first three placements spawn on initialisation. The bomb has its own reserved, single-use slot.
        // A returning, replaced, missing or re-spawned monster is never counted as a destroyed objective.
        private static bool Matches(Session s, Monster actor, Judge.Site slot) =>
            actor.Spawn.InstanceId == slot.Placement && actor.Spawn.BNpcBaseId == slot.BaseId &&
            actor.Spawn.BNpcNameId == slot.NameId && actor.Generation + 1 == slot.Actor.Generation &&
            ReferenceEquals(s.ById.GetValueOrDefault(actor.Spawn.Id), actor) &&
            (actor.State == MonsterState.Engaged && actor.Health > 0 && s.Engaged.Contains(actor) ||
             actor.State == MonsterState.Dead && actor.Health == 0 && !s.Engaged.Contains(actor));

        private static Judge.Result Reject(string reason) => new(Judge.Outcome.Rejected, reason);

        internal Judge.Result Step(FieldWorlds fields, Session s, QuestBattleRun b, long tick, int hp)
        {
            var world = s.World;
            if (!Attempt.Active || !b.Instance || s.Companions.Count != 0 || world.ActorIds.Count != 1 ||
                fields.BattleMonster(s, Rival) is not { } rival || !Matches(s, rival, roster.Rival) ||
                fields.BattleMonster(s, Large) is not { } large || !Matches(s, large, roster.Large) ||
                fields.BattleMonster(s, Small) is not { } small || !Matches(s, small, roster.Small))
                return Reject("contest-roster");
            var beginning = ticket == null;
            if (beginning)
            {
                ticket = new(s.Owner, s.Id, world.Tick, roster, Attempt);
                cursor = world.LastEventSequence;
                // The ordinary auto-caster would choose the nearest enemy, which is the rival.
                // Only initialise the intended objective. A subsequent manual selection takes priority.
                world.AutomaticObjective = large.Spawn.Id;
                if (!world.SetTarget(s.Id, large.Spawn.Id).Accepted) return Reject("contest-target");
            }

            // Use the existing combat cadence as a provisional race pace. The rival can only hit
            // the small rock and does not generate a player kill when it wins.
            long elapsed = world.Tick - ticket!.StartTick;
            if (elapsed > 0 && elapsed % strikeDelay == 0 && rival.Health > 0 && small.Health > 0)
            {
                // Match Engage's quantised coordinates without weakening the placement check.
                static EnemyDefinition Live(Monster m) => m.Spawn.Template with { Position = ToCombat(m.Spawn.Home) };
                if (!world.TryStrikeObjective(Live(rival), Live(small), strike.Damage, out int left))
                    return Reject("contest-strike");
                small.Health = left;
                if (left == 0) fields.Kill(s, small, tick, "contest-objective");
            }

            // Queue 2 is independent of a wave clear. Project estimate: trigger at half of the large
            // rock's HP, keep the rival and both rocks in the arena. Never arm after a decisive hit.
            if (countdown.Phase == Judge.BombPhase.Absent && large.Health > 0 && small.Health > 0 &&
                rival.Health > 0 && 2L * large.Health <= large.Spawn.Template.MaxHealth)
            {
                fields.SpawnWave(s, b, b.Def.Waves[1], tick);
                countdown = new(Judge.BombPhase.Armed, world.Tick + FuseTicks);
            }

            world.EventsSince(cursor, events);
            if (events.Count != world.LastEventSequence - cursor) return Reject("contest-event-gap");
            cursor = world.LastEventSequence;
            bool rivalHit = false, broken = false, defused = false;
            foreach (var e in events)
            {
                if (e.Kind == "damage" && e.TargetId == rival.Spawn.Id && e.Amount > 0) rivalHit = true;
                if (e.Kind == "enemy-removed")
                {
                    // A despawn or replacement under the same key cannot inherit this ticket.
                    // Kill() only removes a placement after the combat world recorded its final hit.
                    if (e.TargetId is not { } id || !s.ById.TryGetValue(id, out var removed) ||
                        removed.State != MonsterState.Dead || world.EnemyIds.Contains(id) ||
                        !(e.Detail == "contest-objective" && removed == small ||
                          e.Detail == "defeated" && events.Any(d => d.Sequence < e.Sequence &&
                              d.Kind == "enemy-defeated" && d.TargetId == id && d.ActorId == s.Id)))
                        return Reject("contest-actor-removed");
                }
                if (e.Kind != "enemy-defeated") continue;
                if (e.ActorId != s.Id) return Reject("contest-unknown-attacker");
                if (e.TargetId == large.Spawn.Id) broken = true;
                if (e.TargetId == "qb59." + Bomb) defused = true;
            }

            if (countdown.Phase == Judge.BombPhase.Armed)
            {
                if (fields.BattleMonster(s, Bomb) is not { } bomb || !Matches(s, bomb, roster.Bomb))
                    return Reject("contest-bomb");
                if (bomb.Health == 0)
                {
                    if (!defused || world.Tick >= countdown.Due) return Reject("contest-defuse-unconfirmed");
                    countdown = countdown with { Phase = Judge.BombPhase.Defused };
                    if (large.Health > 0 && world.TargetOf(s.Id) == null) world.SetTarget(s.Id, large.Spawn.Id);
                }
                else if (world.Tick == countdown.Due)
                    countdown = countdown with { Phase = Judge.BombPhase.Detonated };
            }

            frame = new(ticket, s.Owner, s.Id, b.Def.QuestId, 1, b.Def.QuestBattleId,
                b.Launch.TerritoryId, QuestContest.Keeper, QuestContest.Marker, s.Territory.Map.TerritoryId,
                roster, Judge.Phase.Active, true, world.Tick, hp, rival.Health, large.Health, small.Health,
                countdown, broken ? roster.Player : null, rivalHit);
            if (!beginning) return judge.Observe();
            var result = judge.Begin();
            duplicate = result.Reason == "spent-ticket";
            return result;
        }
    }

    private void UpdateContest(Session s, QuestBattleRun b, ContestRun race, long tick, int hp)
    {
        var result = race.Step(this, s, b, tick, hp);
        if (result.Outcome == Judge.Outcome.Running) return;
        b.OutcomeReason = "qb59-contest:" + result.Reason;
        if (result.Outcome == Judge.Outcome.Won && result.Victory is { } victory &&
            ReferenceEquals(victory.Attempt, race.Attempt) && race.Attempt.Active && runs.QuestContestReady)
        {
            race.Victory = victory;
            Finish(s, b, "won", tick);
        }
        else Finish(s, b, "lost", tick);
    }
}
