using System.Numerics;
using System.Text.Json;
using Reimagined.Runs;
using Reimagined.Server;

namespace Reimagined.OriginalFront;

public sealed partial class Bridge
{
    private const int ArchonReturnPop = 9169125;
    private QuestBattleSpot? archonDestination;

    // Keep the dedicated profile closed when either end lacks a local floor.
    // The portal marker is a candidate return point. The live camera and exit
    // animation have not been observed and are not evidence of completion.
    private bool PrepareArchon(string project)
    {
        archonDestination=null;
        if (!QuestTrialIds.Contains(70057) || !DutyCombat || !a.SpawnDataset || !QuestBattlePrompt.ArchonTrial ||
            !territories.FieldMaps.TryGetValue(140,out var map) || map.BgName!="w1f1" ||
            !map.Pops.TryGetValue(ArchonReturnPop,out var pop)) return false;
        try
        {
            var bindings=QuestBattleInstanceDef.Load(Path.Combine(project,"data/original-client/quest-battles/instance-bindings.json"));
            if (!bindings.TryGetValue(70057,out var def) || !QuestBattleInstanceHost.ValidArchonBinding(def) ||
                !(Vector3.DistanceSquared(pop.Position,new(-461.6102f,22.91083f,-477.1901f))<0.01f) ||
                !(Math.Abs(pop.Facing+1.25189)<0.01) ||
                FieldTerritory.Stand(map.Collision,pop.Position,1.5f,6) is not {} feet ||
                !map.Collision.Mover.CanStandAt(feet) ||
                !FieldWorlds.QuestBattleGrounded(map,QuestBattleInstanceHost.Story(def,"bound",def.ScriptWaves))) return false;
            archonDestination=new(140,pop.Position.X,pop.Position.Y,pop.Position.Z,pop.Facing);
            return true;
        }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException or
            JsonException or KeyNotFoundException or InvalidOperationException or FormatException or ArgumentException or OverflowException)
        {
            Say($"Quest trial 70057 disabled on data or terrain mismatch ({e.GetType().Name})");
            return false;
        }
    }

    // Only a still-live session can hand out its single ticket. Settle after
    // leaving that exact run. An interrupted/rejected claim resumes at the
    // entry marker without awarding progress from the generic win message.
    private BattleStageReceipt? CollectArchonVictory(QuestBattleInstanceHost.Battle b)
    {
        if (!ReferenceEquals(qbInstance?.Current,b) || b is not {Phase:"won",Def.QuestId:70057,Def.QuestBattleId:5060,
            Launch.Territory:140,Eobj:2002252,Instance:4301817} || territory!=1049 || fields.TerritoryOf(CharacterId)!=1049 ||
            fields.QuestBattleOutcome(CharacterId)!="won" || fields.TakeArchonVictory(CharacterId) is not {} receipt)
            return null;
        var l=b.Launch;
        fields.Leave(CharacterId,"quest-battle-won",tick,new TownLocation(l.Territory,l.X,l.Y,l.Z,l.Rot));
        return receipt;
    }
}
