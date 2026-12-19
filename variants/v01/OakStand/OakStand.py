import math, os, traceback
params=dict(StandWidth=700,StandDepth=450,StandHeight=850,GapHeight=150,OakThick=40,PanelThick=24,TiltAngle=5,NoseRadius=40,FootSize=44,FootInset=38,FootEnd=32,PlateDepth=3,PlateLeg=35,PlateWidth=30,PlateInset=75)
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
            dims=sk.sketchDimensions
            orient=af.DimensionOrientations
            for pt,(x,z) in zip(pts,poly):
                for i,e in enumerate([x,z]):
                    if e=='0':
                        sk.geometricConstraints.addHorizontalPoints(sk.originPoint,pt)
                        continue
                    t=pt.geometry
                    loc=ac.Point3D.create(t.x/2,t.y+2,0) if i==0 else ac.Point3D.create(t.x+2,t.y/2,0)
                    dim=dims.addDistanceDimension(sk.originPoint,pt,orient.VerticalDimensionOrientation if i else orient.HorizontalDimensionOrientation,loc)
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
        design.computeAll()
        if any(c.bRepBodies.count!=1 for c in comps.values()):raise RuntimeError('Expected one solid per component')
        for key,c in comps.items():
            bb=c.bRepBodies.item(0).boundingBox
            if bb.minPoint.y < -val('StandDepth')-.001 or bb.maxPoint.y>.001:raise RuntimeError('Depth direction: '+key)
        app.activeViewport.fit()
        em=design.exportManager
        import datetime
        dest=os.path.join(os.path.dirname(__file__),'OakStand_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.f3d')
        if not em.execute(em.createFusionArchiveExportOptions(dest)):raise RuntimeError('F3D export failed')
        app.userInterface.messageBox(dest)
    except Exception:app.userInterface.messageBox(traceback.format_exc())
