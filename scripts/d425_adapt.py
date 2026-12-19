from src.d425_nl import CACHE,dest,prepare,cwd,build,solve,vm,json,np,shutil
def adapt():
    old=json.loads((dest/'C_LC04_info.json').read_text())
    f=CACHE/'d425'/old['hash']
    m=np.load(f/'split.npz')
    x,e,p=m['x'],m['e'],m['p']
    s=vm(np.load(f/'solution.npz')['ip']).max(1)
    pts=[x[e[(s*(p==k)).argmax(),:4]].mean(0).tolist() for k in range(4,12)]
    (dest/'hotspots.json').write_text(json.dumps(pts,indent=2))
    b=prepare('d425','fine','orthotropic',['LC04'],dict(distribution=dict(radius=5.5),mesh_override=dict(fine=22,steel_mm=5,hole_mm=2.2,hotspots=pts)))
    with cwd(b):build('fine','LC04')
    v=solve(b,'D','LC04')
    for file in ['info.json','history.csv','fasteners.csv']:shutil.copy(v/file,dest/('D_LC04_'+file))
if __name__=='__main__':adapt()
