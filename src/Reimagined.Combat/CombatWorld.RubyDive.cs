namespace Reimagined.Combat;

public sealed partial class CombatWorld
{
    // Called solely by the server after the field has validated this exact
    // finite point against the current actor, water column and tick budget.
    // Preserve E11 walking/cast cancellation without leaving the body on land.
    internal void ApplyRubyDiveStep(string characterId,CombatPoint point,double holdSeconds)
    {
        NoteClientWalk(characterId,point,holdSeconds);
        RequireActor(characterId).Position=point;
    }
}
