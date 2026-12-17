using Reimagined.Server;

namespace Reimagined.OriginalFront;

/// <summary>Only the one-time, server-issued placement record can drive an expansion field objective.</summary>
internal static class ExpansionFieldBridge
{
    internal static object? Credit(QuestHost host, string characterId, FieldWorlds.FieldDeath death, int? dutyInstance)
    {
        if (dutyInstance!=null || death.Kill is not {Generation:>=0,Tick:>0,Level:50} kill ||
            death.Spawn is not {Level:50} spawn || kill.MonsterId!=spawn.Id ||
            kill.BNpcNameId!=spawn.BNpcNameId || kill.TerritoryId!=host.CurrentTerritory?.Invoke()) return null;
        if (kill.TerritoryId==397)
        {
            if (!FieldWorlds.IsConfirmedSupplyDeath(death)) return null;
        }
        else if (kill.TerritoryId!=401 || spawn.GroupId!="quest.67128" ||
            !QuestHost.TryEventIdentity(spawn.Id,out var quest,out var seq,out var row) ||
            quest!=67128 || seq!=2 || row!=spawn.InstanceId) return null;
        return host.OnExpansionDefeat(characterId,kill.TerritoryId,spawn.InstanceId,spawn.BNpcBaseId,kill.BNpcNameId,
            () => FieldWorlds.TryTakeExpansionDeath(characterId,death,out var receipt) ? receipt : null);
    }
}
