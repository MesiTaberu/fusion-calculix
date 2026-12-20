"""Isolated D427d upper left front fitting. mm, N, MPa."""
import cadquery as cq
import gmsh, numpy as np, subprocess, os
from pathlib import Path
from functools import lru_cache

@lru_cache(None)
def original():
    parts=cq.importers.importStep(os.environ.get('MODEL','studies/d427d/model.step')).solids().vals()
    assert len(parts)==12
    s=next(p for p in parts if p.Center().x<-240 and p.Center().y<-300 and p.Center().z>740)
    holes=[(f.Center().x+320,f.Center().y+360) for f in s.Faces() if f.geomType()=='CONE' and f.Center().z>820]
    assert len(holes)==3 and abs(s.Volume()-36919.23)<.1
    return s,np.array(holes)

def geometry(x):
    s,h=original()
    if x is None:return s
    for sign,w,k in [(1,*x[:2]),(-1,*x[2:])]:
        # Keep y*sign <= w - k*(u-40), u=X+320, y=Y+360
        assert min(w-k*(h[:,0]-40)-sign*h[:,1]) >= 8*np.hypot(1,k)
        poly=[(u-320,sign*v-360) for u,v in [(10,w+30*k),(80,w-40*k),(80,40),(10,40)]]
        s=s.cut(cq.Workplane("XY",origin=(0,0,819.99)).polyline(poly).close().extrude(7).val())
    assert s.isValid() and len(s.Solids())==1
    return s

def deck(s,folder,mesh=4,mode='normal'):
    folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
    path=folder/'part.step';s.exportStep(str(path))
    if not gmsh.isInitialized():gmsh.initialize([],readConfigFiles=False)
    gmsh.option.setNumber('General.Terminal',0)
    gmsh.option.setNumber('Mesh.SecondOrderLinear',int(mode=='normal'))
    gmsh.clear();gmsh.model.occ.importShapes(str(path));gmsh.model.occ.synchronize()
    for name,v in [('Mesh.MeshSizeMin',mesh*.65),('Mesh.MeshSizeMax',mesh),('Mesh.MeshSizeFromCurvature',10),('General.NumThreads',1)]:
        gmsh.option.setNumber(name,v)
    m=gmsh.model.mesh;m.generate(3);m.setOrder(2)
    ids,coords,_=m.getNodes(); xyz=np.zeros((max(ids)+1,3));xyz[ids]=coords.reshape(-1,3)
    e,conn=m.getElementsByType(11);conn=conn.reshape(-1,10)[:,[0,1,2,3,4,5,6,7,9,8]]
    assert len(e)>0 and min(m.getElementQualities(e,'minDetJac'))>0
    u,v,z=(xyz+[320,360,0]).T
    h=original()[1]
    dist=np.linalg.norm(np.stack([u,v],axis=1)[:,None,:]-h,axis=-1)
    # Identical resultants at each seat via linear reproducing weights
    forces={}
    for j in range(3):
        a=np.where((abs(z-826)<1e-5)&(dist[:,j]<7.5))[0]
        A=np.vstack((np.ones(len(a)),u[a]-h[j,0],v[a]-h[j,1]))
        loads=np.linalg.lstsq(A,[100,0,0],rcond=None)[0]
        assert min(loads)>0 and np.allclose(A@loads,[100,0,0])
        forces.update(zip(a,loads))
    assert abs(sum(forces.values())-300)<1e-6
    fixed=ids[z[ids]<790]
    outer=np.unique(m.getElementsByType(9)[1])
    free=[i for i in outer if u[i]>15 and abs(v[i])>9 and 820.1<z[i]<825.9 and min(dist[i])>9]
    def listing(a):return ''.join(','.join(map(str,a[i:i+12]))+'\n' for i in range(0,len(a),12))
    with open(folder/'part.inp','w') as f:
        f.write('*NODE\n')
        for i in ids:f.write('%d,%.8f,%.8f,%.8f\n'%(i,*xyz[i]))
        f.write('*ELEMENT,TYPE=C3D10,ELSET=BODY\n')
        for i,row in zip(e,conn):f.write(str(i)+','+','.join(map(str,row))+'\n')
        if mode=='beso':
            f.write('*MATERIAL,NAME=METAL\n*ELASTIC\n210000.,0.3\n*SOLID SECTION,ELSET=KEEP,MATERIAL=METAL\n')
            mask=((u>13)&(dist.min(axis=1)>8))[conn].all(axis=1)
            for name,a in [('KEEP',e[~mask]),('TRIM',e[mask])]:f.write('*ELSET,ELSET='+name+'\n'+listing(a))
        f.write('*NSET,NSET=FIX\n'+listing(fixed)+'*NSET,NSET=LOAD\n'+listing(list(forces)))
        if mode=='shape':f.write('*NSET,NSET=DESIGNNODES\n'+listing(free)+'*DESIGNVARIABLES,TYPE=COORDINATE\nDESIGNNODES\n')
        if mode!='beso':f.write('*MATERIAL,NAME=METAL\n*ELASTIC\n210000.,0.3\n*SOLID SECTION,ELSET=BODY,MATERIAL=METAL\n')
        f.write('*STEP\n*STATIC\n*BOUNDARY\nFIX,1,3\n*CLOAD\n')
        for i,w in forces.items():f.write('%d,3,-%.10f\n'%(i,w))
        if mode=='normal':f.write('*NODE PRINT,NSET=LOAD\nU\n*NODE PRINT,NSET=FIX\nRF\n*EL PRINT,ELSET=BODY\nS\n')
        f.write('*NODE FILE\nU\n*END STEP\n')
        if mode=='shape':f.write('*STEP\n*SENSITIVITY\n*OBJECTIVE\nSTRESS,DESIGNNODES,10.,200.\n*FILTER,TYPE=LINEAR,DIRECTION WEIGHTING=YES\n4.\n*NODE FILE\nSEN\n*END STEP\n')
    return forces

def solve(x,folder,mesh=4):
    s=geometry(x);forces=deck(s,folder,mesh)
    r=subprocess.run(['ccx','part'],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
    if r.returncode or 'Job finished' not in r.stdout or '*ERROR' in r.stdout:raise RuntimeError(r.stdout[-800:])
    data=(Path(folder)/'part.dat').read_text().strip().split('\n\n')
    from io import StringIO
    U,R,S=[np.loadtxt(StringIO(data[i])) for i in [-5,-3,-1]]
    assert np.linalg.norm(R[:,1:].sum(axis=0)-[0,0,300])<.02
    a,b,c,d,e,f=S[:,2:8].T
    vm=np.sqrt(((a-b)**2+(b-c)**2+(c-a)**2)/2+3*(d*d+e*e+f*f))
    return [s.Volume()*.00785,-sum(forces[int(i)]*z for i,_,_,z in U)/300,np.percentile(vm,99),max(vm)]
if __name__=='__main__':
    for mode in ['shape','beso']:deck(original()[0],mode,4,mode)
    print(solve(None,'base'))
