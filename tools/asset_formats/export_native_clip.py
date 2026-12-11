"""Export exactly one Havok animation using the mature XAT native evaluator.

The distributed XAT ToFbxAnimation uses skeletonIdx for animation selection.
Isolating the requested animation and binding into a single-animation container
before adding the skeleton avoids that upstream defect without editing curves.
"""
from pathlib import Path
import argparse,json,subprocess,hashlib

def export(tool,source,skeleton,index,output):
    tool,source,skeleton,output=map(lambda p:Path(p).resolve(),(tool,source,skeleton,output))
    output.parent.mkdir(parents=True,exist_ok=True)
    blank=output.with_suffix('.empty.hkt');single=output.with_suffix('.single.hkt');combined=output.with_suffix('.combined.hkt')
    report={'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'skeleton':str(skeleton),'animation_index':index,'commands':[],'workaround':'Isolate animation and binding before FBX export: upstream XAT ToFbxAnimation ignores animationIdx.'}
    for args in [['createContainer',str(blank)],['addAnimation',str(blank),str(source),str(index),str(single)],['addSkeleton',str(single),str(skeleton),'0',str(combined)],['getStats',str(combined)],['toFbxAnimation',str(combined),'0','0',str(output)]]:
        result=subprocess.run([str(tool),*args],capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
        report['commands'].append({'arguments':args,'code':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        if result.returncode:raise RuntimeError(report['commands'][-1])
        if args[0]=='getStats' and result.stderr.strip()!='1/1/1':raise RuntimeError('Expected exactly one skeleton, animation and binding')
    report['output']=str(output);report['output_sha256']=hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix('.export.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tool','source','skeleton','output']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--index',type=int,required=True);a=p.parse_args()
    print(json.dumps(export(a.tool,a.source,a.skeleton,a.index,a.output),indent=2))
