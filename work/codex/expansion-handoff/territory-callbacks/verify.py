"""Verify the source, export the opt-in observation patch, then test it in isolation."""
import importlib.util
import json
import os
import subprocess
import tempfile
from pathlib import Path
from collect_native import collect, HERE


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1)+"\n",encoding="utf8",newline="\n")


def make_patch(catalog):
    parts = []
    for name, content in [("rule.py",(HERE/"rule.py").read_text(encoding="utf8")),
                          ("territories.json",json.dumps(catalog,separators=(",",":")))]:
        path = "tools/quest-territory-observation/"+name
        lines = content.rstrip().splitlines()
        parts.extend([f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
                      f"@@ -0,0 +1,{len(lines)} @@", *["+"+line for line in lines]])
    patch = HERE/"territories.patch"
    patch.write_text("\n".join(parts)+"\n",encoding="utf8",newline="\n")
    return patch


def main():
    data = collect()
    rows = data["matched"]
    catalog = [[r["quest"],r["stage"],r.get("territory"),r.get("bit")] for r in rows]
    assert all(r.get("r10",{}).get("sourceMatches") and r["r10"]["listenerMatches"] for r in rows)
    assert all(r["r10"]["officialProgress"] is False for r in rows)
    focus = [r for r in rows if r["quest"]==70058]
    assert [(r["stage"],r["territory"],r["bit"],r["listenerSlot"],r["levels"],r["r10"]["hasRouteStep"]) for r in focus] == [
        (3,1053,1,9,[[2,9169135]],False), (5,1053,1,19,[[4,9224259]],False), (7,212,1,29,[[6,10107838]],False)]
    for row in focus:
        level = data["markerRows"][row["levels"][0][1]]
        assert (level["Territory"],level["Type"],level["Object"],level["Radius"]) == (row["territory"],51,0,3.0)
    checked = 0
    patch = make_patch(catalog)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        subprocess.run(["git","apply","--no-index",str(patch)],cwd=tmp,check=True,
                       env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(HERE)))
        spec = importlib.util.spec_from_file_location("replayed_rule",Path(tmp)/"tools/quest-territory-observation/rule.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        for quest, stage, area, bit in catalog:
            args = (quest, stage, 5020000, 1)
            assert m.player_accept(*args) is None
            for changed in ((quest,-1,5020000,1),(0,stage,5020000,1),(quest,stage,5020001,1),
                            (quest,stage,5020000,2),(quest,stage,5020000,True)):
                assert m.player_accept(*changed,enabled=True) is None
            for zone in (area or 200,99999,None,False):
                for flags in (None,{}, {bit:False}, {bit:True}, {bit:1}, {9:False}):
                    if area is None:
                        expected = True
                    elif type(zone) is not int:
                        expected = None
                    elif zone!=area:
                        expected = False
                    else:
                        observed = flags.get(bit) if isinstance(flags,dict) else None
                        expected = not observed if type(observed) is bool else None
                    assert m.player_accept(*args,zone,flags,enabled=True) is expected
                    checked += 1
    data["inputsReplayed"] = checked
    write_json(HERE/"verified.json",data)
    print(f"{len(rows)} proven; {len(data['open'])} OPEN; {checked} player inputs; {sum(not r['r10']['hasRouteStep'] for r in rows)} absent from route steps")


if __name__ == "__main__":
    main()

