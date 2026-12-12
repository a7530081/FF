"""Verify final duty to reported reward for two main quests. Synthetic fixtures only."""
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE=Path(__file__).resolve().parent
HAND=HERE.parent
WORK=HAND.parent
ROOT=WORK.parents[1]
BASE="9524bd0d940844a4e58374cde9e266754343a1eb"
sys.path[:0]=[str(HAND/"multi-talk-flags"),str(HAND/"stable-books")]
import driver
import replay as stable


def catalog(tree):
    temp=tree/"book"
    temp.mkdir()
    shutil.copyfile(stable.HERE/"stable.patch",tree/"stable.patch")
    stable.HERE=tree
    shared=stable.isolate(temp)
    full=shared.module("full",HAND/"full-named-catalog/verify.py")
    assert full.common is shared
    full.BASE=BASE
    dst=tree/"whole"
    dst.mkdir()
    book,_,_,report=full.compose(dst)
    # Only 65939/2 differs on E26-live2. Keep both reviewed, unregistered books reproducible.
    assert report["sha256"] in {shared.read(HAND/"multi-talk-audit/verified.json")["fullDigest"],
                               "cb11a72a78e3f95847b7f8e4a7a8a060652ea86fe7dd6581dd216cd0be22dffc"}
    rows=shared.read(book/"catalog.json")
    assert len(rows["quests"])==5239 and rows["registered"] is False
    (tree/driver.BOOK).mkdir(exist_ok=True,parents=True)
    shared.write(tree/driver.BOOK/"complete.json",rows)
    return {r["questId"]:r for r in rows["quests"] if r["questId"] in (67881,67882,69179,69180)}


def main():
    cases=json.loads(subprocess.check_output([sys.executable,"-B","-X","utf8",HERE/"check_native.py"],cwd=HERE))
    def setup(tree):
        book=catalog(tree)
        for c in cases:
            row=book[c["quest"]]
            assert not row["enabled"]
            target=row["receiver"]
            assert (target["enpcBaseId"],target["territoryId"],target["levelRow"])==(c["npc"],c["area"],c["level"])
            assert row["rewards"]["gil"]==c["gil"]
        shutil.copyfile(HERE/"Fixture.cs.in",tree/"src/Reimagined.Runs/FixtureFinal.cs")
        (tree/"cases.json").write_text(json.dumps(cases),encoding="utf8")
    original=HAND/"flight-currents/flight-currents.patch"
    target="src/Reimagined.Runs/ClientTravel.cs"
    extra=["data/jobs","data/original-client/items","data/original-client/charamake-tc.json",
           driver.BOOK/"quest-exp.json",driver.BOOK/"playable.json","data/original-client/travel","config/travel/flight.json"]
    with TemporaryDirectory(dir=HERE) as tmp:
        with zipfile.ZipFile(io.BytesIO(subprocess.check_output(["git","archive","--format=zip",BASE,target],cwd=ROOT))) as z:
            crlf=b"\r\n" in z.read(target)
        content=original.read_bytes().replace(b"\r\n",b"\n")
        at=content.index(b"diff --git ",10)
        hunk=content[:at]
        if crlf:
            hunk=b"".join(line.replace(b"\n",b"\r\n") if line[:1] in (b"+",b"-",b" ") and not line.startswith((b"+++",b"---")) else line
                          for line in hunk.splitlines(keepends=True))
        local=Path(tmp)/"flight.patch"
        local.write_bytes(hunk+content[at:])
        path="src/Reimagined.Runs/FinalDuty.cs"
        lines=(HERE/"FinalDuty.cs.in").read_text(encoding="utf8").rstrip().splitlines()
        body=[f"diff --git a/{path} b/{path}","new file mode 100644","--- /dev/null","+++ b/"+path,
              f"@@ -0,0 +1,{len(lines)} @@",*["+"+line for line in lines]]
        patch=HERE/"finish.patch"
        patch.write_text("\n".join(body)+"\n",encoding="utf8",newline="\n")
        result=driver.replay(HERE,BASE,[local,patch],setup,extra)
    data=dict(base=BASE,registered=False,synthetic=True,live=False,cases=cases,result=result)
    (HERE/"verified.json").write_text(json.dumps(data,indent=1)+"\n",encoding="utf8",newline="\n")
    print(result)


if __name__=="__main__":
    main()
