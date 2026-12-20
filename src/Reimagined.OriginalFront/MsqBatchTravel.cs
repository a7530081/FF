using System.Numerics;
using System.Text.Json;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    // The pinned catalogue owns the quest-layer PopRange. It need not be in the
    // public map's marker list. Resolve its exact floor before changing the journal.
    private MsqBatchLanding? PrepareMsqTravel(Career career, MsqBatchLanding target)
    {
        if (career.OwnerId != Owner || career.CharacterId != CharacterId ||
            RoomWarpNow() is not { InCombat:false, InDuty:false, DeathReturning:false, Mounted:false, ZonePending:false } ||
            qbInstance?.Current != null || fields.InQuestBattle(CharacterId) || target.Pop <= 0 ||
            !float.IsFinite(target.Yaw) || !float.IsFinite(target.Position.LengthSquared()) ||
            territories.Map(target.Territory) is not { Kind:"town" or "indoor" or "field" } map) return null;
        if (career.ClientTravel is { Flying:true } or { Diving:true } or { Swimming:true } ||
            !fields.CanVisitWithJob(career,target.Territory)) return null;
        if (fields.Present(CharacterId))
        {
            if (fields.TerritoryOf(CharacterId) != territory ||
                fields.View(career,tick)?.Self is not { Health:>0, Down:false, MountId:0, MountCall:null,
                    Loading:false, Jump:null } self || self.Id != CharacterId) return null;
        }
        else if (career.ActiveRunId != null || !territories.Maps.ContainsKey(territory)) return null;

        var p = target.Position;
        if (FieldWorlds.StoryDive(target))
            return target.Territory==territory && fields.CanEnterStoryDive(career,target) ? target : null;
        bool field = map.Kind == "field";
        // Match the town save's millimetre rounding and the field mover's second
        // ground query. A nearby floor or a different deck is not this landing.
        if (ExactLanding(map,field ? p.X : Math.Round(p.X,3),p.Y,field ? p.Z : Math.Round(p.Z,3))
            is not Vector3 feet) return null;
        if (field)
        {
            if (!fields.Territories.TryGetValue(target.Territory,out var world) ||
                FieldTerritory.Stand(world.Map.Collision,feet) is not Vector3 projected ||
                !(Vector3.DistanceSquared(projected,feet) < 0.000001f)) return null;
        }
        else
        {
            if (fields.IsField(target.Territory) || !territories.Maps.ContainsKey(target.Territory)) return null;
            feet.Y = (float)Math.Round(feet.Y,3);
        }
        if (map.Exits.Any(exit => exit.Contains(feet + new Vector3(0,.9f,0)))) return null;
        return target with { Position = feet };
    }

    // The request and its reply are synchronous under the bridge gate. Keep the
    // quest-result ahead of the warp/zone, including in the in-process host probe.
    private object EmitMsqTravel(object questAnswer, MsqBatchBridge.Travel trip)
    {
        lock (gate)
        {
            var request = trip.Frame;
            var target = trip.Landing;
            var p = target.Position;
            var ctx = (long)request["ctx"]!;
            var questId = (int)request["questId"]!;
            var op = request["op"]!.GetValue<string>();
            bool AtSource() => CharacterId == trip.Actor.CharacterId && territory == trip.Source &&
                (fields.IsField(territory) ? StudyPlayerFeet() : townFeet) == trip.Origin;
            var reply = JsonSerializer.SerializeToElement(questAnswer,json);
            var index = outbox.Count;
            Emit(questAnswer);
            if (reply.TryGetProperty("accepted",out var ok) && ok.ValueKind == JsonValueKind.True &&
                reply.GetProperty("type").GetString() == "quest-result" && reply.GetProperty("ctx").GetInt64() == ctx &&
                reply.GetProperty("questId").GetInt32() == questId && reply.GetProperty("op").GetString() == op && AtSource())
            {
                string reason = $"MSQ {questId} PopRange {target.Pop}";
                try
                {
                    if (FieldWorlds.StoryDive(target))
                    {
                        if ((questId==69951 && op=="interact" || questId==68020 && op=="talk") &&
                            fields.EnterStoryDive(Op("quest-dive"),target))
                        {
                            ZoneChanged();
                            return questAnswer;
                        }
                    }
                    else if (territory == target.Territory && !fields.Present(CharacterId))
                    {
                        WarpInsideTown(Math.Round(p.X,3),Math.Round(p.Y,3),Math.Round(p.Z,3),Math.Round(target.Yaw,4),reason);
                        return questAnswer;
                    }
                    else if (ArriveTravel(target.Territory,p.X,p.Y,p.Z,target.Yaw,reason)) return questAnswer;
                }
                catch (Exception error) when (error is RuleException or ArgumentException or InvalidOperationException or KeyNotFoundException)
                { Say($"MSQ {questId} arrival refused: {error.GetType().Name}"); }
            }
            // No reply has left the gate. Reverse only our newly accepted step,
            // and only if the same character still stands at the original site.
            if (op == "complete")
            {
                Say($"MSQ {questId} completed and paid. Travel to PopRange {target.Pop} failed.");
                return questAnswer;
            }
            if (AtSource() && (trip.Restore == null || trip.Restore()))
            {
                var refusal = new { type="quest-result",ctx,op,questId,accepted=false,reason="batch-move-failed" };
                outbox[index] = JsonSerializer.Serialize(refusal,json);
                return refusal;
            }
            Emit(new { type="travel-failed",op,reason="batch-move-interrupted",territory=target.Territory });
            return questAnswer;
        }
    }
}
