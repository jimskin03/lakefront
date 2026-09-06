"""Repeatable presentation refinements, also applied by build_home.py."""
import bpy, math
from pathlib import Path
from mathutils import Vector

def apply():
    full=bpy.data.scenes['01 - Full apartment']
    root=Path(__file__).resolve().parents[1]
    for filename in ['floor plan.png','electrical.png','sanitary.png','cold water.png']:
        im=bpy.data.images.get(filename)
        if im is None:im=bpy.data.images.load(str(root/'references'/filename),check_existing=True)
        im.use_fake_user=True
        if not im.packed_file:im.pack()
    # Preserve physical sky illumination but use a neutral, uninterrupted
    # exterior background instead of the sky model's dark ground hemisphere.
    world=full.world;n=world.node_tree.nodes;l=world.node_tree.links
    n.clear()
    out=n.new('ShaderNodeOutputWorld')
    sky=n.new('ShaderNodeTexSky');sky.sky_type='MULTIPLE_SCATTERING'
    sky.sun_elevation=math.radians(43);sky.sun_rotation=math.radians(150);sky.altitude=.03
    bg=n.new('ShaderNodeBackground');bg.inputs['Strength'].default_value=.32;l.new(sky.outputs[0],bg.inputs[0])
    visible=n.new('ShaderNodeBackground');visible.inputs['Color'].default_value=(.72,.78,.84,1);visible.inputs['Strength'].default_value=1.6
    rays=n.new('ShaderNodeLightPath');maximum=n.new('ShaderNodeMath');maximum.operation='MAXIMUM'
    l.new(rays.outputs['Is Camera Ray'],maximum.inputs[0]);l.new(rays.outputs['Is Transmission Ray'],maximum.inputs[1])
    mix=n.new('ShaderNodeMixShader');l.new(maximum.outputs[0],mix.inputs[0]);l.new(bg.outputs[0],mix.inputs[1]);l.new(visible.outputs[0],mix.inputs[2]);l.new(mix.outputs[0],out.inputs[0])
    studio=bpy.data.worlds.get('Cutaway studio environment') or bpy.data.worlds.new('Cutaway studio environment')
    studio.use_nodes=True;studio.node_tree.nodes.get('Background').inputs['Color'].default_value=(.60,.65,.71,1)
    studio.node_tree.nodes.get('Background').inputs['Strength'].default_value=.35
    for name in ['02 - Cutaway overview','03 - Top plan']:
        sc=bpy.data.scenes[name];sc.world=studio;sc.view_settings.exposure=.40
        for o in sc.objects:
            if o.type=='LIGHT' and 'overhead softbox' in o.name:o.data.energy=1650
    full.view_settings.exposure=.35
    # Tone values are fixed assignments so repeated application does not drift.
    colors=['726B60','9A8F7F','B5AA98','C4B9A6','A49784']
    def linear(h):
        rgb=[int(h[i:i+2],16)/255 for i in (0,2,4)]
        return [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    for i in range(7):
        mat=bpy.data.materials.get('Oak plank tone %02d'%i)
        ramp=next(n for n in mat.node_tree.nodes if n.type=='VALTORGB')
        for el,col in zip(ramp.color_ramp.elements,colors):el.color=tuple(c*(.62+i*.045) for c in linear(col))+(1,)
    # Less ceiling and more floor in the walkthrough comparison camera.
    cam=bpy.data.objects['Living - towards facade']
    cam.rotation_euler=(Vector((1.45,10.62,1.24))-cam.location).to_track_quat('-Z','Y').to_euler()
    hero=bpy.data.objects['Apartment - cutaway overview'];hero.data.ortho_scale=18.7
    hero.rotation_euler=(Vector((4.5,5.2,1.2))-hero.location).to_track_quat('-Z','Y').to_euler()
    bath=bpy.data.objects['Bath 2 - fittings']
    bath.location=((356-42)*9/456,(632-464)*10.778/542,1.58)
    target=Vector(((407-42)*9/456,(632-383)*10.778/542,1.03))
    bath.rotation_euler=(target-bath.location).to_track_quat('-Z','Y').to_euler()
    plan=bpy.data.scenes['03 - Top plan']
    # Room names belong on the unobstructed overhead drawing.
    # Keep the oblique model view free of text hidden behind its section walls.
    doll=bpy.data.scenes['02 - Cutaway overview']
    for ob in list(doll.collection.objects):
        if ob.type=='FONT':doll.collection.objects.unlink(ob)
    bpy.data.objects['9.000 m'].location.y=11.12
    if not bpy.data.objects.get('Plan depth dimension'):
        cu=bpy.data.curves.new('Plan depth dimension','FONT');cu.body='10.778 m';cu.size=.15;cu.align_x='CENTER'
        ob=bpy.data.objects.new('Plan depth dimension',cu);plan.collection.objects.link(ob)
        ob.location=(9.55,5.389,-.25);ob.rotation_euler.z=math.pi/2;cu.materials.append(bpy.data.materials['Label'])
        cu=bpy.data.curves.new('Plan dimension lines','CURVE');cu.dimensions='3D';cu.bevel_depth=.006;cu.bevel_resolution=1
        lines=[[(0,10.98),(9,10.98)],[(9.4,0),(9.4,10.778)]]
        for x,y in [(0,10.98),(9,10.98),(9.4,0),(9.4,10.778)]:lines.append([(x-.065,y-.065),(x+.065,y+.065)])
        for coords in lines:
            sp=cu.splines.new('POLY');sp.points.add(len(coords)-1)
            for p,(x,y) in zip(sp.points,coords):p.co=(x,y,-.25,1)
        ob=bpy.data.objects.new('Plan dimension lines',cu);plan.collection.objects.link(ob);cu.materials.append(bpy.data.materials['Label'])

if __name__=='__main__':
    apply()
    bpy.context.window.scene=bpy.data.scenes['02 - Cutaway overview']
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
    print('VISUAL_SETTINGS_SAVED',flush=True)
