import math, os, traceback
params=dict(StandWidth=700,StandDepth=450,StandHeight=850,GapHeight=150,OakThick=40,PanelThick=24,TiltAngle=10,NoseRadius=40,FootSize=44,FootInset=38,FootEnd=32,PlateDepth=3,PlateLeg=35,PlateWidth=30,PlateInset=75)
derived=dict(Rise='StandHeight-OakThick-GapHeight',HalfTop='StandWidth/2-Rise*tan(TiltAngle)',WallX='PanelThick/cos(TiltAngle)',InnerBase='StandWidth/2-WallX',InnerTop='HalfTop-WallX',ShelfTop='InnerBase-PanelThick*tan(TiltAngle)',UnderOak='StandHeight-OakThick')
def values(angle):
    d=dict(params,TiltAngle=math.radians(angle),tan=math.tan,cos=math.cos,sin=math.sin)
    for k,v in derived.items(): d[k]=eval(v,d)
    return lambda s:eval(s,d)
# Coordinates X right, Y back, Z up. Rear is Y=0.
def parts():
    p=[('Oak', [('-HalfTop','UnderOak'),('HalfTop','UnderOak'),('HalfTop','StandHeight'),('-HalfTop','StandHeight')],'0','StandDepth'),
       ('Bottom',[('-InnerBase','GapHeight'),('InnerBase','GapHeight'),('ShelfTop','GapHeight+PanelThick'),('-ShelfTop','GapHeight+PanelThick')],'0','StandDepth')]
    cuts=[]
    for side,s in [('L','-'),('R','')]:
        def x(a): return s+'('+a+')'
        p.append(('Side'+side,[(x(a),b) for a,b in [('StandWidth/2','GapHeight'),('InnerBase','GapHeight'),('InnerTop','UnderOak'),('HalfTop','UnderOak')]],'0','StandDepth'))
        for end in ['Front','Rear']:
            front=end=='Front'
            p.append(('Foot'+side+end,[(x('StandWidth/2-FootInset'+a),b) for a,b in [('', '0'),('-FootSize','0'),('-FootSize','GapHeight'),('','GapHeight')]],'StandDepth-FootEnd-FootSize' if front else 'FootEnd','FootSize'))
            for up in [True,False]:
                a,b=('InnerTop','UnderOak') if up else ('ShelfTop','GapHeight+PanelThick')
                sign='+' if up else '-'
                pts=[('',''),('-PlateLeg',''),('-PlateLeg',sign+'PlateDepth'),
                     ('+PlateDepth/cos(TiltAngle)-PlateDepth*tan(TiltAngle)' if up else '+PlateDepth/cos(TiltAngle)+PlateDepth*tan(TiltAngle)',sign+'PlateDepth'),
                     (sign+'PlateLeg*sin(TiltAngle)+PlateDepth*cos(TiltAngle)',('-' if up else '+')+'PlateLeg*cos(TiltAngle)+PlateDepth*sin(TiltAngle)'),
                     (sign+'PlateLeg*sin(TiltAngle)',('-' if up else '+')+'PlateLeg*cos(TiltAngle)')]
                item=(('Upper' if up else 'Lower')+side+end,[(x(a+i),b+j) for i,j in pts],'StandDepth-PlateInset-PlateWidth' if front else 'PlateInset','PlateWidth')
                cuts.append((item,('Side'+side,'Oak' if up else 'Bottom')))
    return p,cuts

def run(context):
    import adsk.core as ac, adsk.fusion as af
    app=ac.Application.get()
    try:
        doc=app.documents.add(ac.DocumentTypes.FusionDesignDocumentType)
        design=af.Design.cast(app.activeProduct)
        if hasattr(af,'DesignIntentTypes') and design.designIntent!=af.DesignIntentTypes.HybridDesignIntentType:
            design.designIntent=af.DesignIntentTypes.HybridDesignIntentType
        design.designType=af.DesignTypes.ParametricDesignType
        design.fusionUnitsManager.distanceDisplayUnits=af.DistanceUnits.MillimeterDistanceUnits
        root=design.rootComponent
        vi=ac.ValueInput.createByString
        for k,v in list(params.items())+list(derived.items()):
            u='deg' if k=='TiltAngle' else 'mm'
            design.userParameters.add(k,vi(v if isinstance(v,str) else str(v)+' '+u),u,'Oak stand')
        def val(e):return design.unitsManager.evaluateExpression(e,'mm')
        comps={}
        def new(name):
            c=root.occurrences.addNewComponent(ac.Matrix3D.create()).component
            c.name=name
            comps[name]=c
            return c
        def prism(c,item,cut=False):
            name,poly,start,depth=item
            sk=c.sketches.add(c.xZConstructionPlane)
            sk.name=name+'_section'
            pts=[]
            for x,z in poly:
                pt=sk.modelToSketchSpace(ac.Point3D.create(val(x),0,val(z)))
                pts.append(sk.sketchPoints.add(pt))
            for pt in pts:pt.isFixed=False
            dims=sk.sketchDimensions
            orient=af.DimensionOrientations
            known={}
            for pt,(x,z) in zip(pts,poly):
                for i,e in enumerate([x,z]):
                    if (i,e) in known:
                        fn=sk.geometricConstraints.addHorizontalPoints if i else sk.geometricConstraints.addVerticalPoints
                        fn(known[i,e],pt)
                        continue
                    known[i,e]=pt
                    if e=='0':
                        sk.geometricConstraints.addHorizontalPoints(sk.originPoint,pt)
                        continue
                    t=pt.geometry
                    loc=ac.Point3D.create(t.x/2,t.y+2,0) if i==0 else ac.Point3D.create(t.x+2,t.y/2,0)
                    try:dim=dims.addDistanceDimension(sk.originPoint,pt,orient.VerticalDimensionOrientation if i else orient.HorizontalDimensionOrientation,loc)
                    except Exception:raise RuntimeError((name,x,z,i,pt.isFixed,pt.isFullyConstrained,pt.geometry.asArray(),sk.geometricConstraints.count))
                    dim.parameter.expression=('abs('+e+')')
            for i,pt in enumerate(pts):
                sk.sketchCurves.sketchLines.addByTwoPoints(pts[i-1],pt)
            ex=c.features.extrudeFeatures
            op=af.FeatureOperations
            inp=ex.createInput(sk.profiles.item(0),op.CutFeatureOperation if cut else op.NewBodyFeatureOperation)
            forward=sk.sketchToModelSpace(ac.Point3D.create(0,0,1)).y<0
            if not forward:start='-('+start+')' if start!='0' else start
            if start!='0':inp.startExtent=af.OffsetStartDefinition.create(vi(start))
            inp.setOneSideExtent(af.DistanceExtentDefinition.create(vi(depth)),af.ExtentDirections.PositiveExtentDirection if forward else af.ExtentDirections.NegativeExtentDirection)
            if cut:inp.participantBodies=[c.bRepBodies.item(0)]
            feat=ex.add(inp)
            feat.name=name+('_Pocket' if cut else '_Stock')
            sk.isVisible=False
            return feat
        boards,plates=parts()
        for item in boards:
            name,poly,start,depth=item
            c=new(name)
            if name=='Oak':
                # Extra material avoids the fillet's limiting case R = thickness.
                prism(c,(name,[(x,'UnderOak-5 mm' if z=='UnderOak' else z) for x,z in poly],start,depth))
                edges=ac.ObjectCollection.create()
                for edge in c.bRepBodies.item(0).edges:
                    q=edge.pointOnEdge
                    if abs(q.y+val('StandDepth'))<1e-5 and abs(q.z-val('StandHeight'))<1e-5: edges.add(edge)
                fs=c.features.filletFeatures
                fi=fs.createInput()
                fi.edgeSetInputs.addConstantRadiusEdgeSet(edges,vi('NoseRadius'),False)
                fs.add(fi).name='Upper_front_only'
                prism(c,('Plane_under',[('-HalfTop-1 mm','UnderOak-6 mm'),('HalfTop+1 mm','UnderOak-6 mm'),('HalfTop+1 mm','UnderOak'),('-HalfTop-1 mm','UnderOak')],'0','StandDepth'),True)
            else:prism(c,item)
        for item,targets in plates:
            prism(new(item[0]),item)
            for target in targets:prism(comps[target],item,True)
        for name,c in comps.items():
            body=c.bRepBodies.item(0)
            body.name=name
            if name.startswith(('Foot','Oak','Side','Bottom')):
                rgb=(167,157,143) if name.startswith('Foot') else (206,171,126)
                try:
                    ap=design.appearances.itemByName('Finish_'+name)
                    if not ap:ap=design.appearances.addByCopy(body.appearance,'Finish_'+name)
                    for prop in ap.appearanceProperties:
                        if ac.ColorProperty.cast(prop):
                            prop.value=ac.Color.create(*rgb,255)
                    body.appearance=ap
                except Exception:app.log(traceback.format_exc())
        mat=app.materialLibraries.itemByName('Fusion マテリアル ライブラリ').materials.itemById('PrismMaterial-254')
        lib=app.materialLibraries.itemByName('Fusion 外観ライブラリ')
        oak=design.appearances.addByCopy(lib.appearances.itemById('Prism-144'),'White oak finish')
        gr=design.appearances.addByCopy(lib.appearances.itemById('Prism-116'),'Matte greige')
        gr.appearanceProperties.itemById('opaque_albedo').value=ac.Color.create(168,158,145,255)
        for name,c in comps.items():
            body=c.bRepBodies.item(0)
            if name.startswith(('Oak','Bottom','Side','Foot')):
                body.material=mat
                body.appearance=gr if name.startswith('Foot') else oak
        print(comps['Oak'].bRepBodies.item(0).material.name,oak.name)
        import json,datetime
        stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        base=os.path.join(os.path.dirname(__file__),'OakStand10_'+stamp)
        log=[]
        def check(angle,radius):
            design.userParameters.itemByName('TiltAngle').expression=str(angle)+' deg'
            design.userParameters.itemByName('NoseRadius').expression=str(radius)+' mm'
            if not design.computeAll():raise RuntimeError('Recompute failed')
            ac.Application.get().activeViewport.refresh()
            for idx in range(design.timeline.count):
                obj=design.timeline.item(idx).entity
                if getattr(obj,'healthState',None) in [af.FeatureHealthStates.ErrorFeatureHealthState,af.FeatureHealthStates.WarningFeatureHealthState]:
                    raise RuntimeError('Timeline '+str(idx)+' '+getattr(obj,'errorOrWarningMessage',''))
            objects=ac.ObjectCollection.create()
            bbs={}
            for occ in root.allOccurrences:
                if occ.bRepBodies.count!=1:raise RuntimeError(occ.name)
                body=occ.bRepBodies.item(0)
                if not body.isSolid:raise RuntimeError('Not solid '+occ.name)
                objects.add(body)
                bb=body.preciseBoundingBox
                bbs[occ.component.name]=[v*10 for v in list(bb.minPoint.asArray())+list(bb.maxPoint.asArray())]
            if objects.count!=16:raise RuntimeError('Expected 16 solids')
            top=bbs['Oak']
            lower=[v for n,v in bbs.items() if not n.startswith('Foot')]
            measured=[max(v[3] for v in lower)-min(v[0] for v in lower),max(v[4] for v in lower)-min(v[1] for v in lower),max(v[5] for v in lower),min(v[2] for v in lower),top[3]-top[0]]
            expected=[700,450,850,150,700-1320*math.tan(math.radians(angle))]
            if any(abs(a-b)>.01 for a,b in zip(measured,expected)):raise RuntimeError(str(measured))
            radii=[e.geometry.radius*10 for e in comps['Oak'].bRepBodies.item(0).edges if ac.Arc3D.cast(e.geometry)]
            if not any(abs(r-radius)<.001 for r in radii):raise RuntimeError('Nose radius '+str(radii))
            inp=design.createInterferenceInput(objects)
            result=design.analyzeInterference(inp)
            if result is None:raise RuntimeError('No interference result')
            collisions=[]
            for i in range(result.count):
                r=result.item(i)
                if r.interferenceBody is None:raise RuntimeError('Missing interference body')
                collisions.append([r.entityOne.name,r.entityTwo.name,abs(r.interferenceBody.volume)*1000])
            log.append(dict(angle=angle,radius=radius,body_count=objects.count,width_depth_height_gap_top_mm=measured,bounds_mm=bbs,intersections_mm3=collisions))
            with open(base+'.json','w',encoding='utf8') as f:json.dump(log,f,indent=2)
            if any(row[2]>1e-5 for row in collisions):raise RuntimeError('Interference '+str(collisions))
        for a,r in [(10,40),(5,40),(10,38),(10,40)]:check(a,r)
        vp=app.activeViewport
        cam=vp.camera
        cam.isSmoothTransition=False
        cam.cameraType=ac.CameraTypes.OrthographicCameraType
        cam.target=ac.Point3D.create(0,-22.5,42.5)
        cam.eye=ac.Point3D.create(80,-190,98)
        cam.upVector=ac.Vector3D.create(0,0,1)
        cam.isFitView=True
        vp.camera=cam
        vp.fit()
        vp.refresh()
        em=design.exportManager
        if not em.execute(em.createFusionArchiveExportOptions(base+'.f3d')):raise RuntimeError('F3D export failed')
        if not vp.saveAsImageFile(base+'.png',1800,1600):raise RuntimeError('Image export failed')
        app.userInterface.messageBox(base+'.f3d')
    except Exception:app.userInterface.messageBox(traceback.format_exc())


