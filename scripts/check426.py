import json,gmsh as g,numpy as np
from pathlib import Path
def check(name):
    p=Path('variants')/name/'cad'
    data=json.loads((p/'parts.json').read_text())
    g.initialize()
    try:
        g.option.setNumber('General.Terminal',0)
        occ=g.model.occ
        solids=occ.importShapes(str(p/'stand.step'))
        occ.synchronize()
        assert len(solids)==len(data)==12
        distance=[]; holes={}; cones=0
        for dim,i in solids:
            c=occ.getCenterOfMass(dim,i)
            key=min(data,key=lambda k:np.linalg.norm(np.array(c)-data[k]['cog']))
            distance.append(abs(occ.getMass(dim,i)/data[key]['volume']-1))
            for _,f in g.model.getBoundary([(dim,i)],oriented=False):
                typ=g.model.getType(2,f)
                if typ=='Cone':cones+=1
                if typ=='Cylinder':
                    lo,hi=g.model.getParametrizationBounds(2,f)
                    r=round(1/max(abs(g.model.getPrincipalCurvatures(f,(lo+hi)/2)[i][0]) for i in (0,1)),3)
                    holes[r]=holes.get(r,0)+1
        assert max(distance)<1e-6 and cones==48
        print(name,holes,cones,max(distance))
        return dict(cylinder_radii=holes,cones=cones,max_relative_volume_error=max(distance),solids=len(solids))
    finally:g.finalize()
if __name__=='__main__':
    Path('docs/results/d426/cad.json').write_text(json.dumps({x:check(x) for x in ['d425','d426']},indent=2))
