"""Produce alternatives for three existing packs without changing any existing public entry point's behavior."""
from pathlib import Path
import difflib,subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
BASE='c7c326c'
def patch(name,src,changes,tests,extra):
    blocks=[]
    for path,replacements in [(src,changes),(tests,extra)]:
        original=subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':'+path]).decode('utf8').replace('\r\n','\n')
        after=original
        for old,new in replacements:
            assert after.count(old)==1,(path,old[:80])
            after=after.replace(old,new)
        blocks+=['diff --git a/'+path+' b/'+path+'\n',*difflib.unified_diff(original.splitlines(True),after.splitlines(True),'a/'+path,'b/'+path,n=3)]
    (HERE/(name+'.patch')).write_text(''.join(blocks),encoding='utf8',newline='\n')
quests='src/Reimagined.Runs/RunService.Quests.cs'
travel='src/Reimagined.Runs/RunService.Travel.cs'
qs='tests/Reimagined.Quests.Checks/Program.cs'
ts='tests/Reimagined.Travel.Checks/Program.cs'
sig='public ShopOutcome ShopBuyback(Operation operation, int shopId, int index)'
original='        if (index < 0 || index >= list.Count) return No("bad-index");'
patch('shops',quests,[(sig+' => store.Mutate(operation, new { kind = "shop-buyback",',
sig+' => ShopBuyback(operation, shopId, index, validateShop: false);\n\n    public ShopOutcome ShopBuyback(Operation operation, int shopId, int index, bool validateShop) => store.Mutate(operation, new { kind = validateShop ? "shop-buyback-validated" : "shop-buyback",'),
(original,'''        if (validateShop)
        {
            if (shopCatalog is null) return No("shops-unavailable");
            if (shopCatalog.Find(shopId) is null) return No("unknown-shop");
        }
'''+original)],qs,[('    var back = s.ShopBuyback(Op(), shop, 0);','''    Eq("bad-index", s.ShopBuyback(Op(), -1, 5).Reason, "default uses legacy index check");
    Eq("unknown-shop", s.ShopBuyback(Op(), -1, 0, validateShop: true).Reason, "enabled validates shop");
    Eq(gil, s.GetCharacter("owner", "character").Career.Gil, "refusal preserves gil");
    Eq(1, s.Buyback("character").Count, "refusal preserves row");
    var back = s.ShopBuyback(Op(), shop, 0, validateShop: true);''')])
sig='public TravelOutcome Aethernet(Operation operation, int fromId, int toId, TravelCtx ctx)'
original='        if (from.Group == 0 || from.Group != to.Group || fromId == toId)'
patch('teleport',travel,[(sig+' => store.Mutate(operation, new { kind = "travel-aethernet",',
sig+' => Aethernet(operation, fromId, toId, ctx, validateSource: false);\n\n    public TravelOutcome Aethernet(Operation operation, int fromId, int toId, TravelCtx ctx, bool validateSource) => store.Mutate(operation, new { kind = validateSource ? "travel-aethernet-validated" : "travel-aethernet",'),
(original,'''        if (validateSource && (ctx.Territory != 0 ? ctx.Territory : career.TownLocation?.TerritoryId) != from.Territory)
            return TravelOutcome.No("aethernet", "wrong-source-territory");
'''+original)],ts,[('    Attune(s, Gridania);\n    Eq("not-same-network"', '''    True(s.Aethernet(Op(), Uldah, shards[0].Id, Field(t: 140)).Accepted, "original caller uses stored network eligibility");
    var before = s.GetCharacter("owner", "character").Career.TownLocation;
    Eq("wrong-source-territory", s.Aethernet(Op(), Uldah, shards[0].Id, Field(t: 140), validateSource: true).Reason, "enabled checks supplied territory");
    Eq(before, s.GetCharacter("owner", "character").Career.TownLocation, "refusal preserves position");
    True(s.Aethernet(Op(), Uldah, shards[0].Id, Field(t: 130), validateSource: true).Accepted, "enabled accepts valid source");
    Attune(s, Gridania);
    Eq("not-same-network"''')])
sig='public TravelOutcome Water(Operation operation, string mode, bool diveAllowed, bool fromFlight = false)'
old='            case "swim": if (st.Mounted != 0 && st.Flying)'
patch('mounts',travel,[(sig+' => store.Mutate(operation, fromFlight ?',
sig+' => Water(operation, mode, diveAllowed, fromFlight, releasePartyMounts: false);\n\n    public TravelOutcome Water(Operation operation, string mode, bool diveAllowed, bool fromFlight, bool releasePartyMounts) => store.Mutate(operation, releasePartyMounts ? (object)new { kind = "travel-water-party-release", operation.CharacterId, mode, diveAllowed, fromFlight } : fromFlight ?'),
(old,'''            case "swim" when releasePartyMounts:
                if (st.Mounted != 0 && st.Flying) return TravelOutcome.No("water", "flying");
                var released = st.Passengers.Keys.ToList();
                st.Mounted = 0;
                st.Passengers.Clear();
                st.CompanionMounts.Clear();
                st.Swimming = true;
                return Fill("water", career, st, TCat(), released: released);
'''+old)],ts,[('Check("swim_dive_surface_states_and_speeds",', '''Check("swimming_party_mount_release_is_opt_in", () =>
{
    foreach (var enabled in new[] { false, true })
    {
        var service = Fresh("swim-party-" + enabled);
        service.UnlockMount(Op(), mountIds.Duo);
        service.Mount(Op(), mountIds.Duo, Field());
        var seated = service.SeatCompanions(Op(), ["seat", "other"], Field());
        True(seated.Passengers.ContainsKey("seat") && seated.CompanionMounts!.ContainsKey("other"), "party mounted");
        var result = enabled ? service.Water(Op(), "swim", true, false, releasePartyMounts: true) : service.Water(Op(), "swim", true);
        True(result.Accepted && result.Mounted == 0 && result.Passengers.Count == 0, "both enter water");
        Eq(enabled, result.Released.Contains("seat"), "release notification is opt-in");
        Eq(!enabled, result.CompanionMounts!.ContainsKey("other"), "independent mount cleared only when enabled");
    }
});

Check("swim_dive_surface_states_and_speeds",''')])
