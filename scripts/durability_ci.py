"""CPU-only D425 verification runner. The remote payload never receives ADC."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

import psutil
from src.durability import run, out, docs, ROOT, cfg
from src.durmetal import pair,inputs


def execute(profile,backend):
    assert profile in ('pilot','full')
    os.chdir(ROOT)
    t=time.monotonic()
    target=ROOT/'out'
    target.mkdir(exist_ok=True)
    reason=''
    if backend=='colab':
        from scripts.dispatch import colab
        with tempfile.TemporaryDirectory() as tmp:
            reason=colab(Path(tmp),['--durability',profile,'remote'],
                         os.environ.pop('COLAB_ADC_JSON',''),True)
        if not reason:
            return
        print(reason)
        backend='github'
    os.environ.pop('COLAB_ADC_JSON',None)
    os.environ['DUR_WORKERS']=str(min(2,max(1,psutil.virtual_memory().available//(5*1024**3)),
                                      max(1,(os.cpu_count() or 1)//4)))
    run('A',['center1000'] if profile=='pilot' else [])
    high=json.loads((out/'A/center1000/info.json').read_text())
    *_,ids,xyz,low=inputs('A')
    stress=pair('A','center1000',ids,low)['goodman'].max()
    if profile=='full':
        from src import durmetal,durjoint,durwood,durcreep,durcycle,durhistory
        for level in ['B','C']:run(level,['center1000'])
        durmetal.export()
        durmetal.convergence()
        durwood.run(out/'A',docs.parent/'durwood')
        durjoint.run()
        durcreep.calculate()
        durcreep.summarize()
        for mu,inc in [(0.3,1.),(0.,1.),(0.3,.5)]:durcycle.cycles(mu,inc)
        durhistory.main()
        for module in ['durability','durjoint','durwood','durcreep']:
            shutil.copytree(docs.parent/module,target/module,dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns('README.md'))
        shutil.copytree(out/'fields',target/'fields',dirs_exist_ok=True)
    actual='colab' if backend=='remote' else backend
    for f in target.glob('durcreep/jobs.json'): f.unlink()
    for tag in ['base','center1000']:
        for filename in ['info.json','fasteners.csv','history.csv']:
            shutil.copyfile(out/'A'/tag/filename,target/(tag+'_'+filename))
    record=dict(backend=actual,reason=reason,seconds=time.monotonic()-t,profile=profile,
                sha=os.getenv('GITHUB_SHA'),config=cfg,goodman_MPa=float(stress))
    (target/'durability.json').write_text(json.dumps(record,indent=2))
    (target/'report.md').write_text(
        f"## D425 {profile} / {actual}\n\n中央1000 N・A水準  最大鉛直 {high['uz']:.5f} mm、"
        f"Goodman補正振幅 {stress:.4f} MPa、反力残差 {high['residual_N']:.2e} N。"
        f"所要 {record['seconds']:.1f} 秒。10年寿命の実測検証は未完了。 {reason}\n",encoding='utf8')


if __name__=='__main__':
    execute(*sys.argv[1:])
