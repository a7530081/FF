"""Regression runner. Apply only in a temporary copy and compare to the three original offline reports."""
import contextlib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
ROOT=WORK.parents[1]
HW=WORK/"hw-base"
BASE="e324d3ad29f81f07091389228ef2675d109e8c43"
PROJECT="work/codex/hw-base/optional-quests/project.py"
ALT="work/codex/hw-base/relic-first-step/relic.patch"
SUITES={"complete":HERE.parent/"full-named-catalog","talk":HW/"optional-talk-route","trade":HW/"two-step-trades"}


def git(*args,location=ROOT):
    env=os.environ|{"GIT_CEILING_DIRECTORIES":str(HERE)}
    return subprocess.check_output(["git",*map(str,args)],cwd=location,env=env)


def isolate(tree):
    assert not git("diff","--name-only",BASE,"HEAD","--",PROJECT,ALT)
    dst=tree/PROJECT
    dst.parent.mkdir(parents=True)
    dst.write_bytes(git("show",BASE+":"+PROJECT))
    for patch in (HERE/"stable.patch",ROOT/ALT):
        for opts in (["--check"],[]):
            git("apply","--no-index",*opts,patch,location=tree)
    proposal=json.loads((tree/"data/original-client/quests/proposals/relic-first-step.json").read_bytes())
    row,=proposal["quests"]
    assert proposal["registered"] is row["enabled"] is row["clientEvidenceComplete"] is False
    assert row["questId"]==67748 and row["nativeId"]=="JobRel101_02212"
    # The copied module resolves its original read-only sources. All outputs are redirected below.
    code=dst.read_text(encoding="utf8")
    marker="HERE=Path(__file__).resolve().parent"
    assert code.count(marker)==1
    dst.write_text(code.replace(marker,"HERE=Path("+repr(str((ROOT/PROJECT).parent))+")"),encoding="utf8")
    sys.path.insert(0,str(dst.parent))
    import project
    assert Path(project.__file__).resolve()==dst.resolve()
    before=project.jobs.existing_catalogs()
    expected={int(k) for k in project.read(project.HERE/"inventory.json")["new"]}
    assert len(expected)==621
    assert before.keys()&expected=={67748} and before[67748]=={ALT}
    assert not project.existing().keys()&expected
    probe=project.jobs.existing_catalogs
    try:
        # Another source for the exact same ID must survive the route-specific correction.
        # Use the same mapping interface as the real registry for job inserts.
        from collections import defaultdict
        project.jobs.existing_catalogs=lambda:defaultdict(set,{67748:{ALT,"published"},67747:{"independent"}})
        aliases=project.existing()
        assert aliases[67748]=={"published"} and aliases[67747]=={"independent"}
    finally:
        project.jobs.existing_catalogs=probe
    return project


def check(name):
    src=SUITES[name]
    with TemporaryDirectory(dir=HERE) as temp:
        tree=Path(temp)
        shared=isolate(tree)
        out=tree/"result"
        out.mkdir()
        for f in ("Check.cs","Fixture.cs","TradeRule.cs.txt"):
            if (src/f).exists():
                shutil.copyfile(src/f,out/f)
        sys.path.insert(0,str(src))
        if name=="trade":
            # Two independently shipped helpers are both named audit.py. The job helper
            # retains its own imported reference. Let the trade harness resolve its local audit.
            used=sys.modules.pop("audit",None)
            assert used is None or Path(used.__file__).resolve()==(HW/"routes/audit.py").resolve()
            test=shared.module("stable_trade",src/"replay.py")
            assert test.route.core is shared
        else:
            test=shared.module("stable_test",src/"verify.py")
            assert (test.common if name=="complete" else test.core) is shared
        if name=="talk":
            # The old helper accepts a synthetic snapshot and reads verify.py from its own source path.
            code=(src/"check_front.py").read_text(encoding="utf8")
            (out/"check_front.py").write_text("import sys\nsys.path.insert(0,"+repr(str(src))+")\n"+code,encoding="utf8")
        test.HERE=out
        assert not git("diff","--name-only",test.BASE,BASE,"--","src/Reimagined.Runs","data/jobs",
                       "work/original-client-run/event_flow.py","data/original-client/items",
                       "data/original-client/quests/playable.json","data/original-client/quests/quest-exp.json")
        test.BASE=BASE
        with contextlib.redirect_stdout(io.StringIO()):
            test.main()
        previous=shared.read(src/"verified.json")
        rebuilt=shared.read(out/"verified.json")
        assert rebuilt==dict(previous,base=BASE),name
        extra={"talk":["sources.json","candidates.md"],"trade":["guarded.json","trade.patch"],"complete":[]}
        for f in extra[name]:
            assert (out/f).read_text(encoding="utf8")== (src/f).read_text(encoding="utf8"),f
        result=dict(originalBase=previous["base"],sameExceptBase=True,otherFiles=extra[name])
        if name=="complete":
            result.update(replay=rebuilt["replay"],catalogSha256=rebuilt["sha256"])
        elif name=="trade":
            result.update(replay=rebuilt["replay"])
        else:
            result.update(stages=rebuilt["twoStages"],successor=rebuilt["successor"])
        print(json.dumps(result))


def main():
    outputs={}
    for name in SUITES:
        proc=subprocess.run([sys.executable,"-B","-X","utf8",str(HERE/"replay.py"),name],
                            capture_output=True,text=True,encoding="utf8",cwd=HERE)
        if proc.returncode:
            raise RuntimeError(name+"\n"+proc.stderr[-2000:])
        outputs[name]=json.loads(proc.stdout)
        print(name,outputs[name],flush=True)
    report={"base":BASE,"shadowed":67748,"overlay":ALT,"originalHwCount":621,"beforeCorrection":620,
            "suites":outputs,"patchSha256":sha256((HERE/"stable.patch").read_bytes()).hexdigest()}
    (HERE/"verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1] in SUITES:
        check(sys.argv[1])
    else:
        main()
