"""Rebuild Lakefront from the supplied Type D2 raster plan and walkthrough.

Run: blender --background --factory-startup --python scripts/build_home.py
All distances are metres. Raster tracing is explicit and editable below.
"""
import bpy, math, random, json, bmesh, sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
RENDERS = ROOT / 'renders'
RENDERS.mkdir(exist_ok=True)
random.seed(19)
WIDTH, DEPTH, HEIGHT, BATH_HEIGHT = 9.0, 10.778, 3.0, 2.65
SX, SY = WIDTH/456, DEPTH/542
def X(px): return (px-42)*SX
def Y(py): return (632-py)*SY
def P(px, py, z=0): return (X(px),Y(py),z)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name != 'Collection': bpy.data.collections.remove(c)
scene = bpy.context.scene
scene.name = '01 - Full apartment'
COL = {}
for key in ['Structure','Floors','Skirting','Windows','Doors','Kitchen','Bath 2','Master Bath','Services','Ceilings','Lighting','Cameras','References']:
    c = bpy.data.collections.new(key)
    scene.collection.children.link(c)
    COL[key] = c
if bpy.data.collections.get('Collection'): bpy.data.collections.remove(bpy.data.collections['Collection'])

def linear(hexstr):
    rgb = [int(hexstr[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb)+(1,)

def material(name, color, rough=.5, metal=0):
    m = bpy.data.materials.new(name); m.diffuse_color=linear(color); m.use_nodes=True
    s=m.node_tree.nodes.get('Principled BSDF')
    s.inputs['Base Color'].default_value=linear(color)
    s.inputs['Roughness'].default_value=rough; s.inputs['Metallic'].default_value=metal
    return m

M={}
for name,color,rough,metal in [
    ('Wall','E8E7E1',.79,0),('Skirting','EEECE6',.4,0),('Door','8E908A',.4,0),
    ('Frame','ACADA6',.32,.35),('Chrome','B9C0C2',.2,.92),('Ceramic','F0EFEB',.17,0),
    ('Counter','D9D9D0',.24,0),('Dark','272D2E',.38,0),('Grout','9A958A',.9,0),
    ('Slab','C5C2B9',.86,0),('Terrace','B6B3A9',.8,0),('Red','A31525',.32,.1),
    ('Label','334844',.8,0),('Ground','E8E7E1',.87,0),('Void','3C4040',.7,0)]:
    M[name]=material(name,color,rough,metal)

def stone(name, low, high, scale=7):
    m=material(name,high,.64)
    n=m.node_tree.nodes; l=m.node_tree.links; bs=n.get('Principled BSDF')
    tex=n.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=scale; tex.inputs['Detail'].default_value=3
    tc=n.new('ShaderNodeTexCoord'); l.new(tc.outputs['Object'],tex.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position=.15; ramp.color_ramp.elements[0].color=linear(low)
    ramp.color_ramp.elements[1].position=.85; ramp.color_ramp.elements[1].color=linear(high)
    l.new(tex.outputs['Fac'],ramp.inputs[0]); l.new(ramp.outputs[0],bs.inputs['Base Color'])
    bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.13; bump.inputs['Distance'].default_value=.012
    l.new(tex.outputs['Fac'],bump.inputs['Height']); l.new(bump.outputs[0],bs.inputs['Normal'])
    return m
M['Tile']=stone('Warm limestone porcelain','9B9589','BFB9AE')
M['Bath tile']=stone('Bathroom grey porcelain','777872','969990')
M['Bath light']=stone('Bathroom warm porcelain','A19E92','C3BFB2')

def wood(name, tint=1, vertical=False):
    m=material(name,'B0A394',.43)
    n=m.node_tree.nodes; l=m.node_tree.links; bs=n.get('Principled BSDF')
    tc=n.new('ShaderNodeTexCoord'); scale=n.new('ShaderNodeVectorMath'); scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(24,8,1.1) if vertical else (22,1.35,3)
    l.new(tc.outputs['Generated' if vertical else 'Object'],scale.inputs[0])
    noise=n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=2.1; noise.inputs['Detail'].default_value=4; noise.inputs['Roughness'].default_value=.66
    l.new(scale.outputs[0],noise.inputs[0])
    ramp=n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i,(pos,col) in enumerate([(.15,'726B60'),(.35,'9A8F7F'),(.53,'B5AA98'),(.69,'C4B9A6'),(.85,'A49784')]):
        el=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(pos)
        el.position=pos; el.color=tuple(c*tint for c in linear(col)[:3])+(1,)
    l.new(noise.outputs['Fac'],ramp.inputs[0]); l.new(ramp.outputs[0],bs.inputs['Base Color'])
    bump=n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.2; bump.inputs['Distance'].default_value=.009
    l.new(noise.outputs['Fac'],bump.inputs['Height']); l.new(bump.outputs[0],bs.inputs['Normal'])
    return m
WOODS=[wood('Oak plank tone %02d'%i,.84+i*.045) for i in range(7)]
M['Cabinet']=wood('Vertical oak kitchen veneer',.91,True)
for name,frost in [('Glass',False),('Frosted glass',True)]:
    m=material(name,'E4EDF0',.24 if frost else .07)
    s=m.node_tree.nodes.get('Principled BSDF'); s.inputs['Transmission Weight'].default_value=1; s.inputs['IOR'].default_value=1.45
    M[name]=m

def put(o,name,col,mat=None,cut='clip'):
    o.name=name
    for c in list(o.users_collection): c.objects.unlink(o)
    COL[col].objects.link(o)
    if mat: o.data.materials.append(mat)
    o['cutaway']=cut
    return o

def cube(name,loc,dim,mat,col='Structure',bevel=0,cut='clip'):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=put(bpy.context.object,name,col,mat,cut); o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        b=o.modifiers.new('Soft manufactured edges','BEVEL'); b.width=bevel; b.segments=2
        b=o.modifiers.new('Corner normals','WEIGHTED_NORMAL')
    return o

def boxpx(name,x1,y1,x2,y2,z,h,mat,col='Structure',bevel=0,cut='clip'):
    return cube(name,((X(x1)+X(x2))/2,(Y(y1)+Y(y2))/2,z+h/2),(abs(x2-x1)*SX,abs(y2-y1)*SY,h),mat,col,bevel,cut)

def cyl(name,loc,r,depth,mat,col='Services',axis=(0,0,1),cut='clip',verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc)
    o=put(bpy.context.object,name,col,mat,cut); o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    b=o.modifiers.new('Edge glints','BEVEL'); b.width=min(r*.12,.005); b.segments=2
    for f in o.data.polygons:f.use_smooth=True
    return o

def ellipsoid(name,loc,dim,mat,col,cut='clip'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=20,location=loc)
    o=put(bpy.context.object,name,col,mat,cut); o.scale=tuple(d/2 for d in dim)
    for f in o.data.polygons:f.use_smooth=True
    return o

def pipe(name,points,r,mat,col='Services',cut='clip'):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D';cu.resolution_u=16;cu.bevel_depth=r;cu.bevel_resolution=3
    sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for p,co in zip(sp.points,points):p.co=(*co,1)
    o=bpy.data.objects.new(name,cu);COL[col].objects.link(o);o.data.materials.append(mat);o['cutaway']=cut
    return o

def prism(name,poly,z,h,mat,col):
    vs=[(*p,z) for p in poly]+[(*p,z+h) for p in poly];n=len(poly)
    fs=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    o=bpy.data.objects.new(name,me);COL[col].objects.link(o);o.data.materials.append(mat);o['cutaway']='keep'
    return o

def surface(name,pxpoly,mat,z=.012):
    return prism(name,[(X(x),Y(y)) for x,y in pxpoly],z,.016,mat,'Floors')

def floorgrid(name,rects,kind='oak'):
    verts=[];faces=[];indices=[]
    mats=WOODS if kind=='oak' else [M['Tile'] if kind=='tile' else M['Bath tile']]
    for px1,py1,px2,py2 in rects:
        xmin,xmax=X(px1),X(px2);ymin,ymax=Y(py2),Y(py1)
        pw,pl=(.185,1.22) if kind=='oak' else (.6,.6)
        c=math.floor(xmin/pw)
        while c*pw<xmax:
            xx=max(xmin,c*pw);xe=min(xmax,(c+1)*pw)
            shift=(c%3)*pl/3 if kind=='oak' else 0
            r=math.floor((ymin-shift)/pl)
            while r*pl+shift<ymax:
                yy=max(ymin,r*pl+shift);ye=min(ymax,(r+1)*pl+shift)
                gap=.001 if kind=='oak' else .0014
                if xe-xx>gap*2 and ye-yy>gap*2:
                    i=len(verts);z=.035 if kind=='oak' else .036
                    verts.extend([(xx+gap,yy+gap,z),(xe-gap,yy+gap,z),(xe-gap,ye-gap,z),(xx+gap,ye-gap,z)])
                    faces.append((i,i+1,i+2,i+3));indices.append(random.randrange(len(mats)))
                r+=1
            c+=1
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);COL['Floors'].objects.link(o);o['cutaway']='keep'
    for m in mats:me.materials.append(m)
    for p,idx in zip(me.polygons,indices):p.material_index=idx
    return o

def wallpart(name,x1,y1,x2,y2,z,h,keep=False):
    o=boxpx(name,x1,y1,x2,y2,z,h,M['Wall'],bevel=.004,cut='keep' if keep else 'clip')
    if z<.01:
        # Skirting follows both wall faces. Intersections disappear inside adjoining walls.
        if x2-x1>y2-y1:
            for yy in (y1-.35,y2+.35):boxpx(name+' / skirting',x1,yy-.3,x2,yy+.3,.035,.085,M['Skirting'],'Skirting',.002)
        else:
            for xx in (x1-.35,x2+.35):boxpx(name+' / skirting',xx-.3,y1,xx+.3,y2,.035,.085,M['Skirting'],'Skirting',.002)
    return o

OPENINGS=[]
def wallh(name,x1,x2,py,t=7,holes=(),h=HEIGHT,keep=False):
    pos=x1
    for a,b,sill,head in sorted(holes):
        if a>pos:wallpart(name,pos,py-t/2,a,py+t/2,0,h,keep)
        if sill:wallpart(name+' / sill',a,py-t/2,b,py+t/2,0,sill,keep)
        if head<h:wallpart(name+' / lintel',a,py-t/2,b,py+t/2,head,h-head,keep)
        OPENINGS.append(dict(wall=name,axis='x',a=a,b=b,sill=sill,head=head))
        pos=b
    if pos<x2:wallpart(name,pos,py-t/2,x2,py+t/2,0,h,keep)

def wallv(name,px,y1,y2,t=7,holes=(),h=HEIGHT,keep=False):
    pos=y1
    for a,b,sill,head in sorted(holes):
        if a>pos:wallpart(name,px-t/2,pos,px+t/2,a,0,h,keep)
        if sill:wallpart(name+' / sill',px-t/2,a,px+t/2,b,0,sill,keep)
        if head<h:wallpart(name+' / lintel',px-t/2,a,px+t/2,b,head,h-head,keep)
        OPENINGS.append(dict(wall=name,axis='y',a=a,b=b,sill=sill,head=head))
        pos=b
    if pos<y2:wallpart(name,px-t/2,pos,px+t/2,y2,0,h,keep)

def window(name,axis,a,b,fixed,sill,head,cols=1,frost=False,keep=False):
    along=(1,0,0) if axis=='x' else (0,1,0)
    center=Vector(((X(a)+X(b))/2,Y(fixed),0) if axis=='x' else (X(fixed),(Y(a)+Y(b))/2,0))
    width=abs((b-a)*(SX if axis=='x' else SY));hh=head-sill
    cut='keep' if keep else 'clip'
    def part(label,u,z,w,h,depth,mat):
        loc=center+Vector(along)*u;loc.z=z
        dims=(w,depth,h) if axis=='x' else (depth,w,h)
        return cube(name+' / '+label,loc,dims,mat,'Windows',.002,cut)
    for u in (-width/2+.025,width/2-.025):part('outer jamb',u,(head+sill)/2,.05,hh,.105,M['Frame'])
    for z in (sill+.025,head-.025):part('outer rail',0,z,width,.05,.105,M['Frame'])
    split=sill+hh*.46
    if not frost:part('fixed-light transom',0,split,width,.042,.085,M['Frame'])
    for i in range(cols):
        cw=(width-.1)/cols;u=-width/2+.05+cw*(i+.5)
        if i:part('mullion',u-cw/2,(head+sill)/2,.044,hh-.1,.09,M['Frame'])
        ranges=[(sill+.05,head-.05)] if frost else [(sill+.05,split-.022),(split+.022,head-.05)]
        for z1,z2 in ranges:
            part('glazing',u,(z1+z2)/2,cw-.035,z2-z1,.006,M['Frosted glass' if frost else 'Glass'])
        # Closed casement sash with a visible interior handle.
        for du in (-cw/2+.018,cw/2-.018):part('sash stile',u+du,(head+split)/2,.022,head-split-.05,.055,M['Frame'])
        handle=part('casement handle',u+cw*.36,split+.28,.018,.12,.028,M['Chrome'])
        if axis=='x':handle.location.y-=.069
        else:handle.location.x-=.069
    part('painted sill',0,sill-.013,width+.08,.026,.21,M['Skirting'])

def door(name,axis,a,b,fixed,hinge='end',angle=0,inward=1,height=2.15):
    w=(b-a)*(SX if axis=='x' else SY)
    p=Vector((X(a if hinge=='start' else b),Y(fixed),.045) if axis=='x' else (X(fixed),Y(a if hinge=='start' else b),.045))
    direction=Vector((1 if hinge=='start' else -1,0,0)) if axis=='x' else Vector((0,-1 if hinge=='start' else 1,0))
    normal=Vector((0,1,0)) if axis=='x' else Vector((1,0,0))
    d=direction*math.cos(math.radians(angle))+normal*math.sin(math.radians(angle))*inward
    rot=math.atan2(d.y,d.x)
    leaf=cube(name+' / leaf',p+d*(w/2)+Vector((0,0,height/2)),(w-.065,.04,height-.045),M['Door'],'Doors',.008)
    leaf.rotation_euler.z=rot;leaf['estimated_open_angle_degrees']=angle
    for q in (p,p+direction*w):
        cube(name+' / jamb',q+Vector((0,0,height/2)),(.065,.15,height) if axis=='x' else (.15,.065,height),M['Frame'],'Doors',.003)
    mid=p+direction*w/2
    cube(name+' / head',mid+Vector((0,0,height+.012)),(w+.065,.15,.065) if axis=='x' else (.15,w+.065,.065),M['Frame'],'Doors',.003)
    n=Vector((-d.y,d.x,0))
    for sign in [-1,1]:
        hp=p+d*(w-.18)+n*.043*sign;hp.z=1.02
        cyl(name+' / rose',hp,.027,.014,M['Chrome'],'Doors',n)
        if name.startswith('Entrance'):
            pipe(name+' / lever',[hp+n*.016*sign,hp+n*.045*sign,hp+n*.045*sign-d*.11],.011,M['Chrome'],'Doors')
        else:ellipsoid(name+' / knob',hp+n*.025*sign,(.053,.053,.053),M['Chrome'],'Doors')
    for z in (.28,1.08,1.87):cyl(name+' / hinge',p+Vector((0,0,z)),.011,.07,M['Chrome'],'Doors')
    return leaf

# The outside outline is L-shaped; the lower-left recess is the common entrance
# landing and the hatched lower-right strip is an external A/C ledge.
outline=[(42,90),(498,90),(498,483),(347,483),(347,632),(134,632),(134,554),(42,554)]
prism('Apartment structural slab',[(X(x),Y(y)) for x,y in outline],-.21,.23,M['Slab'],'Floors')
surface('Continuous substrate',outline,M['Grout'])
boxpx('Entrance landing - indicative',42,554,134,632,-.17,.17,M['Terrace'],'Floors',.01,'keep')
boxpx('External air-conditioning ledge',347,483,377,623,-.13,.14,M['Terrace'],'Floors',.01,'keep')
floorgrid('Living and hallway / oak',[(50,97,176,144),(50,144,199,550),(176,137,199,144),(199,290,398,344),(294,282,334,290),(294,344,334,351),(398,297,406,337)])
floorgrid('Bedroom 2 / oak',[(207,144,340,282),(249,97,340,144)])
floorgrid('Master bedroom / oak',[(349,97,490,282),(406,282,490,342)])
floorgrid('Bedroom 3 / oak',[(206,351,340,475)])
floorgrid('Kitchen / porcelain',[(141,483,273,623),(141,480,199,483)])
floorgrid('Yard / porcelain',[(281,483,339,623),(273,533,281,574)])
floorgrid('Bath 2 / porcelain',[(347,351,415,475)],'bath')
floorgrid('Master bath / porcelain',[(423,351,490,475)],'bath')
# Replace the two wet utility floor material assignments with porcelain.
for name in ['Kitchen / porcelain','Yard / porcelain']:
    old=bpy.data.objects.get(name)
    if old:bpy.data.objects.remove(old,do_unlink=True)
floorgrid('Kitchen / porcelain',[(141,483,273,623),(141,480,199,483)],'tile')
floorgrid('Yard / porcelain',[(281,483,339,623),(273,533,281,574)],'tile')
floorgrid('North A-C compartment / porcelain',[(183,97,241,137)],'tile')

wallh('North facade',42,498,93.5,7,[(57,167,.30,2.55),(183,239,.22,2.68),(281,319,.42,2.48),(368,436,.40,2.50)],keep=True)
wallv('West party wall',46,90,554,8)
wallv('East party wall',494,90,483,8)
wallh('Entrance wall',42,137,554,8,[(55,111,0,2.28)])
wallv('Kitchen entrance return',137,554,632,8)
wallh('Kitchen and yard outer wall',134,347,628,8,[(299,328,1.1,2.32)])
wallv('Yard outer wall',343,483,632,8)
wallh('Bedrooms and bathrooms rear wall',199,498,479,8,[(299,335,.9,2.46),(350,389,1.77,2.43),(426,467,1.77,2.43)])
wallh('A-C compartment enclosure',176,248,140.5,7)
wallv('A-C compartment bedroom edge',245,90,144,7)
wallv('A-C compartment living edge',179.5,90,140,7,[(99,134,0,2.2)])
wallv('Bedroom 2 west partition',202.5,143,290,7)
wallv('Bedroom 2 east partition',344.5,90,290,9)
wallh('Bedroom 2 hallway partition',199,349,286.5,7,[(294,334,0,2.18)])
wallh('Master bedroom hallway partition',349,403,286.5,7)
wallv('Master bedroom entry',402,286,347,8,[(297,337,0,2.18)])
wallh('Bedroom 3 hallway partition',199,347,347.5,7,[(294,334,0,2.18)])
wallv('Bedroom 3 west partition',202.5,344,483,7)
wallv('Bedroom 3 east partition',343.5,344,483,7)
wallh('Bath 2 entry wall',347,418,347.5,7,[(350,389,0,2.18)])
wallh('Master bath entry wall',418,498,347.5,7,[(425,464,0,2.18)])
wallv('Bathroom dividing wall',419,344,479,8)
wallv('Yard kitchen partition',277,483,628,8,[(533,574,0,2.18),(580,616,1.07,2.43)])
# Boxed soil stacks shown in the plan and visible in the walkthrough.
boxpx('Bath 2 boxed service riser',398,427,415,475,0,BATH_HEIGHT,M['Wall'])
boxpx('Master bath boxed service riser',475,427,490,475,0,BATH_HEIGHT,M['Wall'])

window('Living / three-light facade window','x',57,167,93.5,.30,2.55,3,keep=True)
window('Bedroom 2 / tall casement','x',281,319,93.5,.42,2.48,1,keep=True)
window('Master / twin casement','x',368,436,93.5,.40,2.50,2,keep=True)
window('Bedroom 3 / yard-facing window','x',299,335,479,.90,2.46,1)
window('Bath 2 / high frosted window','x',350,389,479,1.77,2.43,1,True)
window('Master bath / high frosted window','x',426,467,479,1.77,2.43,1,True)
window('Kitchen / yard borrowed light','y',580,616,277,1.07,2.43,1)
window('Yard / service court window','x',299,328,628,1.1,2.32,1)
for x in range(186,239,4):boxpx('A-C facade vertical louvre',x,90,x+1.2,97,.25,2.4,M['Frame'],'Windows',.002,'keep')

door('Entrance','x',55,111,554,'start',0,1,2.23)
door('Bedroom 2','x',294,334,286.5,'end',76,1)
door('Bedroom 3','x',294,334,347.5,'end',76,-1)
door('Master bedroom','y',297,337,402,'end',77,1)
door('Bath 2','x',350,389,347.5,'start',72,-1)
door('Master bath','x',425,464,347.5,'start',72,-1)
door('Yard','y',533,574,277,'end',75,1)
door('A-C compartment','y',99,134,179.5,'start',0,-1)
# Entrance closer and mounted fire extinguisher observed in the video.
cube('Entrance door closer',P(71,550.5,2.15),(.22,.055,.04),M['Chrome'],'Doors',.007)
pipe('Door closer arm',[P(71,550,2.18),P(82,546,2.22),P(91,551,2.25)],.009,M['Chrome'],'Doors')
boxpx('Electrical distribution board',116,548.8,130,552.8,2.07,.40,M['Skirting'],'Services',.007)
boxpx('Distribution board recessed cover',117,548.1,129,548.8,2.11,.31,M['Frame'],'Services',.004)
cyl('Fire extinguisher cylinder',P(122,546,1.04),.067,.36,M['Red'])
ellipsoid('Extinguisher shoulder',P(122,546,1.23),(.133,.133,.08),M['Red'],'Services')
cyl('Extinguisher neck',P(122,546,1.275),.023,.065,M['Chrome'])
cube('Extinguisher lever',P(122,546,1.32),(.12,.024,.013),M['Dark'],'Services',.004)
pipe('Extinguisher hose',[P(122,546,1.30),P(117,545,1.25),P(116,545,.91)],.01,M['Dark'])
cube('Extinguisher label',P(122,542.6,1.04),(.085,.006,.16),M['Skirting'],'Services',.003)

# Kitchen base run: only the fittings visible in the video are modelled.
kx1,kx2=X(142),X(272);ky=Y(623);cw=kx2-kx1
cube('Kitchen cabinet carcass',((kx1+kx2)/2,ky+.31,.455),(cw,.6,.75),M['Dark'],'Kitchen',.006)
cube('Kitchen recessed plinth',((kx1+kx2)/2,ky+.285,.095),(cw-.05,.49,.12),M['Frame'],'Kitchen',.002)
for i in range(5):
    xx=kx1+cw*(i+.5)/5
    if i==2:
        for j in range(3):cube('Kitchen / drawer %d'%(j+1),(xx,ky+.62,.19+j*.211+.10),(cw/5-.006,.021,.20),M['Cabinet'],'Kitchen',.003)
    else:cube('Kitchen / base door %d'%(i+1),(xx,ky+.62,.488),(cw/5-.006,.021,.664),M['Cabinet'],'Kitchen',.003)
cube('Kitchen continuous finger rail',((kx1+kx2)/2,ky+.619,.819),(cw,.018,.024),M['Chrome'],'Kitchen',.001)
counter=cube('Kitchen pale solid worktop',((kx1+kx2)/2,ky+.335,.87),(cw+.015,.67,.055),M['Counter'],'Kitchen',.006)
# Cut the observed single-bowl sink into the countertop.
sinkx=kx2-.48;sinky=ky+.34
cutter=cube('temporary sink cutout',(sinkx,sinky,.88),(.48,.40,.30),None,'Kitchen',.035)
bpy.context.view_layer.objects.active=cutter
for mod in list(cutter.modifiers):bpy.ops.object.modifier_apply(modifier=mod.name)
bo=counter.modifiers.new('Actual sink opening','BOOLEAN');bo.operation='DIFFERENCE';bo.object=cutter
bpy.context.view_layer.objects.active=counter;bpy.ops.object.modifier_apply(modifier=bo.name);bpy.data.objects.remove(cutter,do_unlink=True)
cube('Stainless sink bottom',(sinkx,sinky,.72),(.45,.37,.025),M['Chrome'],'Kitchen',.018)
for xx in (-.235,.235):cube('Stainless sink side',(sinkx+xx,sinky,.797),(.012,.39,.15),M['Chrome'],'Kitchen',.006)
for yy in (-.195,.195):cube('Stainless sink end',(sinkx,sinky+yy,.797),(.48,.012,.15),M['Chrome'],'Kitchen',.006)
cyl('Sink drain',(sinkx,sinky,.738),.032,.008,M['Dark'],'Kitchen')
points=[(sinkx,sinky-.24,.90),(sinkx,sinky-.24,1.13)]
for i in range(17):
    a=math.pi-math.pi*i/16
    points.append((sinkx,sinky-.13+.11*math.cos(a),1.13+.11*math.sin(a)))
points.append((sinkx,sinky-.02,1.07))
pipe('Kitchen gooseneck mixer',points,.012,M['Chrome'],'Kitchen')
cyl('Kitchen mixer base',(sinkx,sinky-.24,.913),.027,.05,M['Chrome'],'Kitchen')
cube('Kitchen backsplash',((kx1+kx2)/2,ky+.009,1.24),(cw,.017,.69),M['Tile'],'Kitchen',.001)
for i in range(1,5):cube('Backsplash vertical grout',(kx1+cw*i/5,ky+.020,1.24),(.0015,.003,.69),M['Grout'],'Kitchen')

def walltiles(name,axis,lo,hi,fixed,z1,z2,mat,col):
    u=lo
    while u<hi-.001:
        ue=min(hi,u+.60);zz=z1
        while zz<z2-.001:
            ze=min(z2,zz+.30)
            dims=(ue-u-.002,.012,ze-zz-.002) if axis=='x' else (.012,ue-u-.002,ze-zz-.002)
            loc=((u+ue)/2,fixed,(zz+ze)/2) if axis=='x' else (fixed,(u+ue)/2,(zz+ze)/2)
            cube(name,loc,dims,mat,col,.001)
            zz=ze
        u=ue

def basin(name,x,y,col):
    # x is the centre of the basin; the plumbing wall is to the east.
    body=cube(name+' / ceramic basin',(x,y,.805),(.48,.54,.16),M['Ceramic'],col,.047)
    cutter=ellipsoid('temporary basin cavity',(x-.025,y,.867),(.39,.43,.26),None,col)
    bo=body.modifiers.new('Concave ceramic bowl','BOOLEAN');bo.operation='DIFFERENCE';bo.object=cutter
    bpy.context.view_layer.objects.active=body;bpy.ops.object.modifier_apply(modifier=bo.name);bpy.data.objects.remove(cutter,do_unlink=True)
    cyl(name+' / waste',(x-.05,y,.747),.023,.006,M['Chrome'],col)
    cyl(name+' / bottle trap',(x+.07,y,.56),.035,.21,M['Chrome'],col)
    pipe(name+' / waste to wall',[(x+.07,y,.48),(x+.28,y,.48)],.022,M['Chrome'],col)
    cyl(name+' / mixer',(x+.17,y,.938),.022,.16,M['Chrome'],col)
    cube(name+' / mixer spout',(x+.10,y,.972),(.17,.034,.029),M['Chrome'],col,.007)
    cube(name+' / mixer lever',(x+.17,y,1.03),(.11,.021,.013),M['Chrome'],col,.004)

def toilet(name,x,y,col):
    # Smooth ceramic bowl; front faces west, tank sits against east wall.
    vs=[];fs=[];segments=48
    rings=[(.10,.13,.14,.05),(.17,.18,.14,0),(.32,.295,.18,-.035),(.405,.31,.19,-.035),(.42,.30,.19,-.035),(.42,.247,.139,-.047),(.32,.218,.119,-.038),(.235,.105,.085,-.02)]
    for z,rx,ry,cx in rings:
        for i in range(segments):
            a=2*math.pi*i/segments;vs.append((x+cx+rx*math.cos(a),y+ry*math.sin(a),z))
    for j in range(len(rings)-1):
        for i in range(segments):fs.append((j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i))
    fs.append(tuple(range((len(rings)-1)*segments,len(rings)*segments)))
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(name+' / bowl',me);COL[col].objects.link(o);me.materials.append(M['Ceramic']);o['cutaway']='clip'
    for p in me.polygons:p.use_smooth=True
    cube(name+' / cistern',(x+.235,y,.625),(.20,.37,.43),M['Ceramic'],col,.055)
    cube(name+' / cistern lid',(x+.235,y,.851),(.211,.388,.027),M['Ceramic'],col,.016)
    cyl(name+' / dual flush',(x+.235,y,.869),.027,.008,M['Chrome'],col)
    # Open seat follows the rim and keeps the bowl legible from above.
    path=[]
    for i in range(65):
        a=i/64*2*math.pi;path.append((x-.04+.277*math.cos(a),y+.165*math.sin(a),.438))
    pipe(name+' / seat',path,.018,M['Ceramic'],col)
    cyl(name+' / water',(x-.045,y,.25),.081,.004,M['Glass'],col)
    pipe(name+' / bidet hose',[(x+.30,y+.28,.57),(x+.23,y+.30,.20),(x+.17,y+.32,.12),(x+.09,y+.31,.23),(x+.18,y+.29,.62)],.01,M['Chrome'],col)

def bathroom(col,xl,xr,door_a,door_b,window_a,window_b,riser_start):
    xmin,xmax=X(xl),X(xr);ynorth=Y(351);ysouth=Y(475)
    walltiles(col+' / west wall tiles','y',ysouth,ynorth,xmin+.008,.04,2.58,M['Bath light'],col)
    walltiles(col+' / east wall tiles','y',Y(427),ynorth,xmax-.008,.04,2.58,M['Bath tile'],col)
    walltiles(col+' / north tiles left','x',xmin,X(door_a),ynorth-.008,.04,2.18,M['Bath light'],col)
    walltiles(col+' / north tiles right','x',X(door_b),xmax,ynorth-.008,.04,2.18,M['Bath light'],col)
    walltiles(col+' / north lintel tiles','x',xmin,xmax,ynorth-.008,2.18,2.58,M['Bath light'],col)
    walltiles(col+' / south tiles below window','x',xmin,X(riser_start),ysouth+.008,.04,1.77,M['Bath light'],col)
    walltiles(col+' / south tiles above window','x',xmin,X(riser_start),ysouth+.008,2.43,2.58,M['Bath light'],col)
    for a,b in [(xl,window_a),(window_b,riser_start)]:
        if b>a:walltiles(col+' / window side tiles','x',X(a),X(b),ysouth+.008,1.77,2.43,M['Bath light'],col)
    walltiles(col+' / riser side tiles','y',ysouth,Y(427),X(riser_start)-.008,.04,2.58,M['Bath tile'],col)
    walltiles(col+' / riser end tiles','x',X(riser_start),xmax,Y(427)+.008,.04,2.58,M['Bath tile'],col)
    cube(col+' / concealed cistern ledge',(xmax-.11,(Y(427)+ynorth)/2,.95),(.22,ynorth-Y(427),1.84),M['Bath tile'],col,.003)
    # The low plumbing ledge is ~1 m high, rather than a tall vanity cabinet.
    ledge=bpy.data.objects.get(col+' / concealed cistern ledge');ledge.dimensions.z=.97;ledge.location.z=.52
    cube(col+' / ledge cap',(xmax-.12,(Y(427)+ynorth)/2,1.02),(.25,ynorth-Y(427),.022),M['Bath tile'],col,.003)
    basin(col+' basin',xmax-.48,Y(375),col)
    toilet(col+' WC',xmax-.54,Y(405),col)
    xx=X(riser_start)-.035;yy=Y(453)
    cyl(col+' / shower mixer',(xx-.015,yy,1.02),.065,.06,M['Chrome'],col,(-1,0,0))
    pipe(col+' / exposed shower riser',[(xx-.04,yy,1.06),(xx-.04,yy,2.02),(xx-.22,yy,2.12),(xx-.38,yy,2.12)],.012,M['Chrome'],col)
    cyl(col+' / shower rose',(xx-.405,yy,2.08),.078,.021,M['Chrome'],col,(.4,0,1))
    cube(col+' / shower floor drain',(xmin+.28,ysouth+.27,.04),(.095,.095,.009),M['Chrome'],col,.005)
    for i in range(5):cube(col+' / drain slots',(xmin+.25+i*.015,ysouth+.27,.046),(.004,.066,.002),M['Dark'],col)
    cyl(col+' / robe hook',(xmin+.04,ynorth-.30,1.60),.026,.032,M['Chrome'],col,(1,0,0))

bathroom('Bath 2',347,415,350,389,350,389,398)
bathroom('Master Bath',423,490,425,464,426,467,475)

# Yard utility bib tap, floor trap, and the exterior ledge parapet.
pipe('Yard bib tap',[P(287,622,1.02),P(287,618,1.02),P(287,617,.965)],.017,M['Chrome'])
cube('Yard tap cross handle',P(287,619,1.075),(.075,.016,.014),M['Chrome'],'Services',.003)
cube('Yard floor trap',P(331,613,.041),(.11,.11,.01),M['Chrome'],'Services',.003)
boxpx('A-C ledge parapet',374,483,377,623,.015,1.10,M['Wall'],'Structure',.005)
boxpx('A-C ledge south upstand',347,620,377,623,.015,1.10,M['Wall'],'Structure',.005)

def socket(name,px,py,z,axis='y',double=False):
    w=.145 if double else .083
    dims=(w,.016,.083) if axis=='y' else (.016,w,.083)
    p=Vector(P(px,py,z));cube(name,p,dims,M['Skirting'],'Services',.004)
    for du in ([-.038,.038] if double else [0]):
        for offset,zz in [(0,.017),(-.014,-.014),(.014,-.014)]:
            loc=p+Vector((du+offset,-.009,zz) if axis=='y' else (-.009,du+offset,zz))
            cube(name+' / socket slot',loc,(.006,.002,.012) if axis=='y' else (.002,.006,.012),M['Dark'],'Services',.001)

for label,x,y,z,axis,double in [
    ('Living low socket',52,224,.31,'x',True),('Living TV outlet',52,282,.31,'x',True),
    ('Living east socket',197,200,.31,'x',True),('Dining outlet',52,442,.31,'x',True),
    ('Bedroom 2 socket',209,190,.31,'x',True),('Bedroom 2 socket north',328,98,.31,'y',False),
    ('Master socket',487,195,.31,'x',True),('Bedroom 3 socket',209,409,.31,'x',True),
    ('Kitchen counter socket',160,620,1.19,'y',True),('Yard washer point',310,621,1.2,'y',False)]:socket(label,x,y,z,axis,double)
for name,x,y,axis in [('Entrance switches',121,550,'y'),('Living switches',197,343,'x'),('Bedroom 2 switches',285,281,'y'),('Bedroom 3 switches',285,352,'y'),('Master switches',408,296,'x'),('Bath switches',392,342,'y'),('Yard switch',271,529,'x')]:
    socket(name,x,y,1.2,axis,True)
for name,px,py in [('Living',118,232),('Dining',120,408),('Bedroom 2',272,194),('Bedroom 3',272,414),('Master',418,203),('Hall',348,317),('Kitchen',207,556)]:
    cyl(name+' / ceiling rose',P(px,py,HEIGHT-.025),.075,.025,M['Skirting'],'Ceilings',cut='omit')
    pipe(name+' / capped lighting wire',[P(px,py,HEIGHT-.04),P(px+1,py,HEIGHT-.21)],.005,M['Dark'],'Ceilings','omit')
for name,rect,height in [('Living and rooms',outline,HEIGHT),('Bath 2',[(347,351),(415,351),(415,475),(347,475)],BATH_HEIGHT),('Master bath',[(423,351),(490,351),(490,475),(423,475)],BATH_HEIGHT)]:
    o=prism(name+' / ceiling',[(X(x),Y(y)) for x,y in rect],height,.12,M['Wall'],'Ceilings');o['cutaway']='omit'
boxpx('Entry ceiling downstand',50,540,199,554,2.64,.36,M['Wall'],'Ceilings',.004,'omit')
boxpx('Window curtain recess bulkhead',50,98,176,110,2.68,.32,M['Wall'],'Ceilings',.004,'omit')
boxpx('Bedroom 2 window bulkhead',249,98,340,110,2.68,.32,M['Wall'],'Ceilings',.004,'omit')
boxpx('Master window bulkhead',349,98,490,110,2.68,.32,M['Wall'],'Ceilings',.004,'omit')

def camera(name,loc,target,lens=24,ortho=None):
    ca=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,ca);COL['Cameras'].objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    ca.lens=lens;ca.clip_start=.05;ca.clip_end=300
    if ortho:ca.type='ORTHO';ca.ortho_scale=ortho
    return o

cams={
    'living':camera('Living - towards facade',P(116,528,1.53),P(115,98,1.42),22),
    'entrance':camera('Living - towards entrance',P(112,135,1.57),P(120,550,1.43),25),
    'kitchen':camera('Kitchen - fitted base cabinets',P(184,493,1.57),P(217,622,1.03),22),
    'master':camera('Master bedroom',P(472,323,1.56),P(391,98,1.39),22),
    'bedroom2':camera('Bedroom 2',P(328,270,1.55),P(277,98,1.38),21),
    'bath':camera('Bath 2 - fittings',P(361,353,1.56),P(392,450,1.20),19),
    'dollhouse':camera('Apartment - cutaway overview',(-10,-13,21),(4.2,5.0,.55),ortho=16.9),
    'plan':camera('Apartment - top plan',(4.5,5.75,24),(4.5,5.75,0),ortho=14.1),
}
def area(name,loc,target,power,size,color=(1,1,1),size_y=None):
    da=bpy.data.lights.new(name,'AREA');da.energy=power;da.shape='RECTANGLE';da.size=size;da.size_y=size_y or size;da.color=color
    o=bpy.data.objects.new(name,da);COL['Lighting'].objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();return o

world=bpy.data.worlds.new('Soft overcast daylight');scene.world=world;world.use_nodes=True
nodes=world.node_tree.nodes;links=world.node_tree.links;bg=nodes.get('Background');bg.inputs['Strength'].default_value=.45
sky=nodes.new('ShaderNodeTexSky');sky.sky_type='MULTIPLE_SCATTERING';sky.sun_elevation=math.radians(43);sky.sun_rotation=math.radians(150);sky.sun_disc=True;sky.altitude=.03
links.new(sky.outputs[0],bg.inputs[0])
area('Living window daylight',P(112,76,1.95),P(112,335,1.0),360,2.2,(.86,.92,1),2.2)
area('Bedroom 2 window daylight',P(300,80,1.6),P(275,240,1.0),150,.82,(.86,.92,1),1.9)
area('Master window daylight',P(400,80,1.8),P(425,245,1.0),260,1.35,(.86,.92,1),1.9)
area('Service court daylight',P(314,650,2.0),P(315,538,1.0),130,1.0,(.88,.93,1),1.6)
area('Bedroom 3 borrowed daylight',P(313,489,1.9),P(275,390,1.0),100,.72,(.92,.96,1),1.3)
for name,px,py,power in [('Living',114,298,45),('Kitchen',210,540,55),('Bedroom 2',272,218,24),('Bedroom 3',276,414,30),('Master',419,224,32),('Hall',347,314,24),('Bath 2',375,397,36),('Master bath',450,397,36),('Yard',312,550,20)]:
    h=BATH_HEIGHT-.10 if 'bath' in name.lower() else HEIGHT-.12
    area(name+' / photographic bounce fill',P(px,py,h),P(px,py,0),power,.85,(1,.96,.9))

def configure(sc,samples=64):
    sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=8;sc.cycles.diffuse_bounces=4;sc.cycles.glossy_bounces=4;sc.cycles.transmission_bounces=6
    sc.cycles.transparent_max_bounces=8
    sc.render.resolution_x=1500;sc.render.resolution_y=1100;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.film_transparent=False
    sc.view_settings.view_transform='AgX';sc.view_settings.exposure=.65
    sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='METERS';sc.unit_settings.scale_length=1
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        sc.cycles.device='GPU'
    except Exception as exc:print('CPU fallback',exc)
configure(scene)
scene.camera=cams['living']
scene['Source footprint width m']=WIDTH;scene['Source footprint depth m']=DEPTH
scene['Ceiling height m - estimate']=HEIGHT
scene['Basis']='Type D2 floor plan + 20250719_102411_1.mp4 walkthrough; unfurnished condition.'
scene['Source alignment']='North means top of supplied drawing; compass orientation is unknown.'
scene['Accuracy']='Raster-derived layout, not a measured survey. Heights and fixture sizes are estimates.'

# Pack the four original drawings into the blend for convenient comparison.
for filename in ['floor plan.png','electrical.png','sanitary.png','cold water.png']:
    path=ROOT/'references'/filename
    if path.exists():
        im=bpy.data.images.load(str(path),check_existing=True);im.use_fake_user=True;im.pack()
        if filename=='floor plan.png':
            o=bpy.data.objects.new('SOURCE - dimensioned Type D2 plan',None);COL['References'].objects.link(o)
            o.empty_display_type='IMAGE';o.data=im;o.empty_display_size=675*SY;o.location=P(295,337.5,-.27)
            o.hide_render=True;o['cutaway']='omit'
COL['References'].hide_viewport=True;COL['References'].hide_render=True

# Render-independent validation of the authored, full-height apartment.
bpy.context.view_layer.update()
assert abs(WIDTH-9)<1e-8 and abs(DEPTH-10.778)<1e-8
assert len([o for o in COL['Doors'].objects if o.name.endswith('/ leaf')])==8
assert all(o.dimensions.x>0 and o.dimensions.y>0 and o.dimensions.z>0 for o in COL['Structure'].objects)
report={
    'blender_version':bpy.app.version_string,'overall_plan_dimensions_m':[WIDTH,DEPTH],
    'ceiling_height_estimate_m':HEIGHT,'bathroom_ceiling_height_estimate_m':BATH_HEIGHT,
    'room_count':{'bedrooms':3,'bathrooms':2,'living_dining':1,'kitchen':1,'yard':1},
    'door_count':8,'window_count_excluding_louvres':8,'full_scene_objects':len(scene.objects),
    'floor_outline_plan_pixels':outline,'raster_scale_m_per_pixel':[SX,SY],
    'openings':OPENINGS,'source_video':'references/20250719_102411_1.mp4',
    'estimated_details':['Ceiling and opening heights','Internal dimensions traced from raster','Sanitary fixture sizes','Materials judged from video lighting','Visible switch and outlet locations','Yard exterior court opening'],
    'not_modelled':['Furniture absent from video','Concealed pipe and cable routing','Neighbouring buildings and landscaping','Whole apartment tower'],
}
(ROOT/'model_notes.json').write_text(json.dumps(report,indent=2),encoding='utf-8')

def cut_scene(name,keep_facade=True):
    print('BUILD_SECTION',name,flush=True)
    sc=bpy.data.scenes.new(name);sc.world=world;configure(sc,64)
    dest={}
    for key in COL:
        if key in ['Ceilings','References']:continue
        c=bpy.data.collections.new(name+' / '+key);sc.collection.children.link(c);dest[key]=c
    dg=bpy.context.evaluated_depsgraph_get()
    for key,collection in COL.items():
        if key in ['Ceilings','References']:continue
        for o in list(collection.objects):
            mode=o.get('cutaway','keep')
            if key in ['Lighting','Cameras']:dest[key].objects.link(o);continue
            if mode=='omit':continue
            if mode=='keep' and (keep_facade or key not in ['Windows','Structure']):dest[key].objects.link(o);continue
            if o.type not in ['MESH','CURVE']:dest[key].objects.link(o);continue
            zs=[(o.matrix_world@Vector(c)).z for c in o.bound_box]
            if max(zs)<=1.12:dest[key].objects.link(o);continue
            if min(zs)>=1.12:continue
            evaluated=o.evaluated_get(dg)
            me=bpy.data.meshes.new_from_object(evaluated)
            bm=bmesh.new();bm.from_mesh(me);bm.transform(o.matrix_world)
            result=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=(0,0,1.12),plane_no=(0,0,1),clear_outer=True,clear_inner=False)
            edges=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
            if edges:
                try:bmesh.ops.holes_fill(bm,edges=edges,sides=0)
                except Exception:pass
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
            new=bpy.data.objects.new(o.name+' / section',me);dest[key].objects.link(new)
    # A seamless studio ground is presentation-only and does not belong to the home.
    groundmesh=bpy.data.meshes.new(name+' ground');groundmesh.from_pydata([(-100,-100,-.27),(100,-100,-.27),(100,100,-.27),(-100,100,-.27)],[],[(0,1,2,3)])
    ground=bpy.data.objects.new('Presentation ground',groundmesh);sc.collection.objects.link(ground);groundmesh.materials.append(M['Ground'])
    da=bpy.data.lights.new(name+' / overhead softbox','AREA');da.energy=1500;da.shape='DISK';da.size=10
    light=bpy.data.objects.new(da.name,da);sc.collection.objects.link(light);light.location=(-2,1,12)
    light.rotation_euler=(Vector((4,5,0))-light.location).to_track_quat('-Z','Y').to_euler()
    return sc

doll=cut_scene('02 - Cutaway overview',True);doll.camera=cams['dollhouse']
plan=cut_scene('03 - Top plan',False);plan.camera=cams['plan'];plan.render.resolution_x=1300;plan.render.resolution_y=1500

def label(sc,text,px,py,size=.19,color=None):
    cu=bpy.data.curves.new(text,'FONT');cu.body=text;cu.size=size;cu.align_x='CENTER';cu.align_y='CENTER';cu.space_line=1.13;cu.extrude=0
    o=bpy.data.objects.new(text,cu);sc.collection.objects.link(o);o.location=P(px,py,.058);cu.materials.append(color or M['Label']);return o
for sc in [doll,plan]:
    for text,px,py,size in [('LIVING / DINING',119,358,.21),('BEDROOM 2',272,212,.20),('MASTER\nBEDROOM',423,217,.22),('BEDROOM 3',267,423,.20),('KITCHEN',210,547,.18),('YARD',310,548,.16),('BATH 2',366,430,.13),('MASTER\nBATH',443,435,.13)]:label(sc,text,px,py,size)
label(plan,'LAKEFRONT',270,40,.34)
label(plan,'TYPE D2  /  THREE BEDROOM APARTMENT',270,58,.13)
label(plan,'9.000 m',270,79,.15)
label(plan,'Layout traced from supplied plan  /  Finishes from walkthrough',270,669,.11)

note='''LAKEFRONT / TYPE D2 APARTMENT

01 - Full apartment: full-height editable model, with cameras for living,
entrance, kitchen, bedrooms and bathroom. Ceilings are hidden in the viewport
for navigation and remain present in interior renders.
02 - Cutaway overview: derived presentation scene, cut at 1.12 m with the
north facade retained. Its shortened walls are not the actual wall heights.
03 - Top plan: a second derived presentation scene with every wall cut.

SOURCE: supplied floor plan (9.000 x 10.778 m overall) and walkthrough video.
Unfurnished condition, oak-look planks, grey doors, white walls, kitchen base
run and two tiled bathrooms. Kitchen follows the video, not schematic furniture.
Compass orientation is unknown; north in code means top of the drawing.

ESTIMATES: 3.00 m ceilings, 2.65 m bathroom ceilings, opening heights,
fixture sizes and internal raster-traced dimensions. Not a measured survey.
No invented loose furniture, hidden MEP routing, or neighbouring tower model.

EDIT: select scene 01, then edit named objects in the room/component collections.
REBUILD: blender --background --factory-startup --python scripts/build_home.py
Renders and the blend are generated beside this script's parent directory.
All materials are procedural; four source drawings are packed into the blend.
'''
txt=bpy.data.texts.new('READ ME - model and accuracy');txt.write(note)
for o in COL['Ceilings'].objects:o.hide_set(True,view_layer=scene.view_layers[0])

# Save an inviting, usable orbit view rather than a blank scene or a ceiling.
sys.path.insert(0,str(ROOT/'scripts'))
from visual_settings import apply as apply_visual_settings
apply_visual_settings()
bpy.context.window.scene=doll
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.clip_end=250
            a.spaces.active.region_3d.view_perspective='PERSP'
            a.spaces.active.region_3d.view_location=(4.4,5.1,.65)
            a.spaces.active.region_3d.view_distance=18
            a.spaces.active.region_3d.view_rotation=cams['dollhouse'].rotation_euler.to_quaternion()
            a.spaces.active.shading.type='MATERIAL'
            a.spaces.active.overlay.show_floor=False
            a.spaces.active.overlay.show_extras=False
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Lakefront_Home.blend'))
print('LAKEFRONT_BUILD_OK',json.dumps({'objects':report['full_scene_objects'],'scenes':len(bpy.data.scenes),'path':bpy.data.filepath}),flush=True)

if '--preview' in sys.argv:
    doll.render.resolution_percentage=60;doll.cycles.samples=24;doll.render.filepath=str(RENDERS/'cutaway_preview.png')
    bpy.ops.render.render(write_still=True,scene=doll.name)
    scene.render.resolution_percentage=60;scene.cycles.samples=24;scene.render.filepath=str(RENDERS/'living_preview.png');scene.camera=cams['living']
    bpy.ops.render.render(write_still=True,scene=scene.name)
elif '--render' in sys.argv:
    for sc,cam,filename in [(doll,cams['dollhouse'],'Lakefront_Cutaway.png'),(plan,cams['plan'],'Lakefront_Plan.png'),(scene,cams['living'],'Living_Room.png'),(scene,cams['entrance'],'Living_to_Entrance.png'),(scene,cams['kitchen'],'Kitchen.png'),(scene,cams['master'],'Master_Bedroom.png'),(scene,cams['bath'],'Bathroom.png')]:
        sc.camera=cam;sc.cycles.samples=96;sc.render.filepath=str(RENDERS/filename)
        bpy.ops.render.render(write_still=True,scene=sc.name)
print('LAKEFRONT_DONE',flush=True)
