import sys
root = sys.argv[1]
def ins(path, anchor, line, before=False):
    p = root + '/' + path
    t = open(p, encoding='utf-8', newline='').read()
    assert t.count(anchor) == 1, (path, anchor, t.count(anchor))
    i = t.index(anchor)
    if before:
        j = t.rfind('\n', 0, i) + 1
        t = t[:j] + line + '\n' + t[j:]
    else:
        j = t.index('\n', i) + 1
        t = t[:j] + line + '\n' + t[j:]
    open(p, 'w', encoding='utf-8', newline='').write(t)
P = 'src/Reimagined.OriginalFront/Program.cs'
ins(P, '    private RoomWarpHost? roomWarps;', '    private readonly E27.HousingHost? housingHost = E27.HousingHost.FromEnvironment(Console.WriteLine);   // E27 wire-housing (OF_HOUSING=1, default off): E27/HousingHost.cs')
ins(P, '            case "raise-answer":', '            case E27.HousingHost.MessageType when housingHost is not null: housingHost.Handle(m, E27.HousingHost.Served(territories), new RoomWarpPorts(RoomWarpNow, ArriveTravel, RoomWarpInside, Say, Console.WriteLine)); break;   // E27 wire-housing (e27_housing_front.py)', before=True)
ins(P, '        RangeRoomChecks.Run(a, dir, Check);', '        E27.HousingChecks.Run(Check);   // E27 wire-housing (E27/HousingHost.cs): sets and restores OF_HOUSING itself')
B = 'work/original-client-run/bridge_front.py'
ins(B, 'try:   # E26-stations: quest event objects', 'import e27_housing_front as ehs   # E27 wire-housing (OF_HOUSING=1, default off): ehs.on_client tests the switch itself', before=True)
ins(B, '            rwp.on_client(self, op, p)', '        ehs.on_client(self, op, p)   # E27 wire-housing: a housing Warp click -> housing-warp to the rules host; never answers the client')
print('ok')
