"""Original stylized bust and identical neutral Cycles setup for the triptych."""
import bpy
import numpy as np
from mathutils import Vector
from fixtures import head
from adapter import mesh, curves


def material(name, color, roughness=.46):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color,1.)
    b.inputs['Roughness'].default_value = roughness
    return m


def bust(bp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scale = bp['head']['unit_m']
    skin = material('Porcelain',(.68,.615,.54))
    hair = material('Graphite',(.087,.117,.157),.34)
    ink = material('Liner',(.025,.033,.05))
    eye = material('Pewter',(.13,.19,.225),.26)
    white = material('Ivory',(.87,.87,.84))
    v,t = head()
    obj = mesh('Head',v*scale,t,skin)
    scene.collection.objects.link(obj)

    def oval(loc, size, m, tilt=0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=np.array(loc)*scale)
        o = bpy.context.object
        o.scale = np.array(size)*scale
        o.rotation_euler[2] = tilt
        o.data.materials.append(m)
        for poly in o.data.polygons:
            poly.use_smooth = True

    def line(x,y,z,width,m):
        o = curves('Contour',[np.column_stack([x,y,z])*scale],m,width*scale)
        scene.collection.objects.link(o)

    oval((0,.095,-1.11),(.288,.302,.63),skin)
    oval((0,.1,-1.62),(1.04,.52,.35),skin)
    for s in (-1,1):
        oval((s*.719,-.015,-.211),(.105,.124,.198),skin)
        oval((s*.295,-.757,-.134),(.186,.045,.098),white,s*.44)
        oval((s*.287,-.795,-.135),(.083,.024,.094),eye,s*.44)
        oval((s*.287,-.814,-.122),(.047,.012,.066),ink,s*.44)
        oval((s*.287-.025,-.834,-.09),(.019,.012,.019),white)
        u = np.linspace(1,-1,24)
        line(s*(.295+.197*u),-.811+.088*u+.028*u*u,-.118+.087*(1-u*u)+.031*u,.024,ink)
        line(s*(.298+.162*u),-.80+.085*u+.012*u*u,.057+.035*(1-u*u)+.022*u,.019,hair)
    u = np.linspace(-1,1,29)
    line(.117*u,-.837+.014*u*u,-.493+.018*u*u,.01,ink)
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.color = (.31,.37,.47)
    for pos, power, size in [((-3,-4,5),13,.44), ((4,-3,1),6,.36), ((1,3,4),17,.34)]:
        bpy.ops.object.light_add(type='AREA',location=np.array(pos)*scale)
        lamp = bpy.context.object
        lamp.rotation_euler = (-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy, lamp.data.size = power*.29,size
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.location = (0,-1,-.031)
    scene.camera.rotation_euler = Vector((0,1,0)).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = 3.42*scale
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 3
    scene.render.film_transparent = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = 400,400
    return obj,hair


def render(folder, label):
    scene = bpy.context.scene
    for a in (0,45,90,180):
        target = Vector((0,0,-.026))
        b = np.radians(a)
        camera = scene.camera
        camera.location = target+Vector((np.sin(b),-np.cos(b),.055))
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = str(folder/f'{label}-{a}.png')
        bpy.ops.render.render(write_still=True)
