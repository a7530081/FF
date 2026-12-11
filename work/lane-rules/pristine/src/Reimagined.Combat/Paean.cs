using Reimagined.Runs;

namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    private string? RemovableStatus(ActorState ally)
    {
        if (IsBound(ally) && ally.Bind!.SourceStatusId == 13) return "bind";
        return ally.Poisons.FirstOrDefault(pair => pair.Value.Definition.Removable && pair.Value.ExpiresAt > Tick).Key;
    }

    private void ApplyPaean(ActorState bard, ActorState ally, AbilityDefinition ability)
    {
        if (RemovableStatus(ally) is { } key)
        {
            var effect = key == "bind" ? key : ally.Poisons[key].Definition.Id;
            if (key == "bind") ally.Bind = null;
            else ally.Poisons.Remove(key);
            Emit("status-cleansed",bard.Id,ally.Id,ability.Id,0,SourceAction(ability),null,effect);
            return;
        }
        ally.PaeanWardAbility = ability;
        ally.PaeanWard = new("wardens-paean",bard.Id,Tick+Seconds(Gameplay.Number(ability,"durationSeconds")),
            0,0,(int)Gameplay.Number(ability,"sourceStatusId"),Tick);
    }

    private bool ConsumePaeanWard(ActorState ally, string effect)
    {
        if (ally.PaeanWard is not { } ward || ward.ExpiresAt <= Tick) return false;
        ally.PaeanWard = null;
        var source = ally.PaeanWardAbility;
        Emit("status-prevented",ward.SourceId,ally.Id,source?.Id,0,source is null ? 0 : SourceAction(source),null,effect);
        return true;
    }
}
