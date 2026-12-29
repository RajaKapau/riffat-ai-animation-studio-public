"""Salsa-QC stage and verification. Called only after pinned input and local rights gates."""
import hashlib
import json
import math
from pathlib import Path
import runpy
import bpy
import numpy as np

qc=runpy.run_path(str(Path(__file__).with_name('qc.py')))
need=qc['need']
ZOOM=.028


def motion(s, values, action=qc['ACTION']):
    curves=qc['curves'](s)
    need(curves.keys()==values.keys(),'QC channel names')
    # Require the declared corrected take, not a similarly named or stale action.
    if action==qc['ACTION']:
        for name,c in curves.items():
            need([p.co.y for p in c.keyframe_points]==values[name],'corrected take')
    else:
        need(action==qc['NORMALIZED'],'motion profile')
        qc['normalized'](values)
    rig=s.objects['Riffat.Pixiv']
    old=rig.animation_data.action
    # Rebuild the evaluated action from the separate reviewed channels.
    new=old.copy()
    old.name='Input.reference'
    new.name=action
    rig.animation_data.action=new
    for name,c in qc['curves'](s,action).items():
        for point,value in zip(c.keyframe_points,values[name],strict=True):
            point.co_ui.y=value
            if action==qc['NORMALIZED']:
                point.interpolation='LINEAR'
        c.update()
    bpy.data.actions.remove(old)
    s.frame_set(1)


def shape(s,name,verts,color):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],[list(range(len(verts)))])
    ob=bpy.data.objects.new(name,mesh)
    s.collection.objects.link(ob)
    ob.parent=s.camera
    ob.visible_shadow=ob.visible_diffuse=ob.visible_glossy=False
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    em=tree.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=(*color,1)
    tree.links.new(em.outputs[0],tree.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    mesh.materials.append(mat)
    return ob


def senja(s):
    # Preserve the embedded toon materials and the QC camera. Adapt Senja's violet ramp.
    z=s.camera.data.ortho_scale
    panel=shape(s,'Senja',[(-z,-.51*z,0),(z,-.51*z,0),(z,.51*z,0),(-z,.51*z,0)],(1,1,1))
    panel.location.z=-10
    tree=panel.data.materials[0].node_tree
    tex=tree.nodes.new('ShaderNodeTexCoord')
    sep=tree.nodes.new('ShaderNodeSeparateXYZ')
    grad=tree.nodes.new('ShaderNodeValToRGB')
    ramp=grad.color_ramp.elements
    ramp[0].color=(.26,.105,.37,1)
    ramp[1].color=(.009,.008,.055,1)
    ramp.new(.54).color=(.054,.043,.245,1)
    tree.links.new(tex.outputs['Generated'],sep.inputs[0])
    tree.links.new(sep.outputs['Y'],grad.inputs[0])
    tree.links.new(grad.outputs[0],tree.nodes.get('Emission').inputs[0])


def key(o,k,v,f):
    setattr(o,k,v)
    o.keyframe_insert(data_path=k,frame=f)


def graphics(s,beats):
    # Adapt revisions/t03/stage.py to camera-relative geometry and measured PCM onsets.
    s.render.use_compositing=True
    s.use_nodes=True
    t=s.node_tree
    t.nodes.clear()
    nodes=[t.nodes.new('CompositorNode'+name) for name in ('RLayers','HueSat','Glare','Composite')]
    for i,n in enumerate(nodes):
        n.location=(i*260,0)
    color,glow=nodes[1:3]
    color.inputs['Saturation'].default_value=1.09
    glow.glare_type='FOG_GLOW'
    glow.threshold=1.4
    glow.size=6
    glow.mix=-.86
    for a,b in zip(nodes,nodes[1:]):
        t.links.new(a.outputs['Image'],b.inputs['Image'])
    ink=(.044,.023,.142)
    gold=(2,.86,.23)
    z=s.camera.data.ortho_scale
    stars=[]
    for side in (-1,1):
        for j in range(5):
            star=shape(s,'Pulse',[(math.cos(i*math.pi/4)*r,math.sin(i*math.pi/4)*r*1.6,0)
                       for i,r in enumerate([1,.31]*4)],gold if j%2==0 else ink)
            star.location=(side*.243*z,((j-2)*.047+side*.22)*z,-1)
            stars.append(star)
    for i,f in enumerate(beats):
        s.timeline_markers.new('Pulse '+str(i+1),frame=f)
        for df,p in [(-2,0),(0,1),(9,0)]:
            key(s.camera.data,'ortho_scale',z*(1-ZOOM*p),f+df)
            for j,star in enumerate(stars):
                key(star,'scale',((.005+.008*p)*z,)*3,f+df+j%5)
    cut=beats[4]
    for i,col in enumerate([gold,ink]):
        panel=shape(s,'Sweep',[(x*z,y*z,0) for x,y in
                    [(-.19,-.64),(.19,-.64),(.19,.64),(-.19,.64)]],col)
        panel.rotation_euler.z=-.21
        for df,x in [(-6,-.7),(0,0),(6,.7)]:
            key(panel,'location',(x*z,0,-.8+i*.1),cut+df+i)
    key(color.inputs['Hue'],'default_value',.5,cut-1)
    key(color.inputs['Hue'],'default_value',.55,cut+1)
    s.frame_set(1)


def stage_check(s,template):
    extra={o.name for o in s.camera.children}
    expected={'Senja'} if template=='T02' else {'Pulse','Sweep','Sweep.001'}|{
        'Pulse.%03d'%n for n in range(1,10)}
    need(extra==expected and all(o.type=='MESH' and not o.hide_render and
         len(o.data.polygons)==1 and len(o.data.materials)==1 and
         len(o.data.vertices)==(8 if o.name.startswith('Pulse') else 4)
         for o in s.camera.children),'stage objects')
    need(s.render.use_compositing==(template=='T03'),'compositor switch')
    if template=='T02':
        need(not s.use_nodes and not s.timeline_markers and
             {n.type for n in s.objects['Senja'].data.materials[0].node_tree.nodes}==
             {'EMISSION','OUTPUT_MATERIAL','TEX_COORD','SEPXYZ','VALTORGB'},'Senja ramp')
        return None
    nodes=s.node_tree.nodes
    chain=['R_LAYERS','HUE_SAT','GLARE','COMPOSITE']
    need([n.type for n in nodes]==chain and all(not n.mute for n in nodes)
         and [(l.from_node.type,l.to_node.type,l.from_socket.name,l.to_socket.name)
              for l in s.node_tree.links]==[(a,b,'Image','Image') for a,b in zip(chain,chain[1:])]
         and nodes[2].glare_type=='FOG_GLOW' and nodes[2].size==6
         and abs(nodes[2].threshold-1.4)<1e-5 and abs(nodes[2].mix+.86)<1e-5
         and abs(nodes[1].inputs['Saturation'].default_value-1.09)<1e-5,'graphics nodes')
    timing=qc['cues'](Path.cwd()/'music.wav')
    beats=timing['frames']
    need(sorted(m.frame for m in s.timeline_markers)==beats and
         all(not m.camera for m in s.timeline_markers),'cue markers')
    s.frame_set(1)
    scale=s.camera.data.ortho_scale
    for f in beats:
        s.frame_set(f)
        need(abs(s.camera.data.ortho_scale-scale*(1-ZOOM))<1e-5
             and abs(s.objects['Pulse'].scale.x-.013*scale)<1e-5,'cue zoom')
    s.frame_set(beats[4])
    need(abs(s.objects['Sweep'].location.x)<1e-5,'wipe')
    s.frame_set(1)
    return timing


def measure(s,adapter,template,action=qc['ACTION']):
    body=s.objects['Body']
    feet={k:[v.index for v in body.data.vertices if any(g.weight>.3 and
            body.vertex_groups[g.group].name in [f'J_Bip_{k}_Foot',f'J_Bip_{k}_ToeBase']
            for g in v.groups)] for k in 'LR'}
    need(all(feet.values()),'foot groups')
    samples={k:[] for k in feet}
    def collect(frame,xyz):
        for side,indices in feet.items():
            samples[side].append(xyz[indices]*1000)
        need(max(abs(b.length-b.bone.length) for b in s.objects['Riffat.Pixiv'].pose.bones)<1e-5,
             'bone lengths')
    timing=stage_check(s,template)
    metrics=adapter['measure'](s,collect)
    def step(side,f):
        a,b=samples[side][f-2:f]
        mask=(a[:,2]<5)&(b[:,2]<5)
        return dict(min_z_mm=float(b[:,2].min()),shared=int(mask.sum()),
                    median_xy_mm=float(np.median(np.linalg.norm((b-a)[mask,:2],axis=1)))
                    if mask.any() else None)
    contact={side:{str(f):step(side,f) for f in range(2,121)} for side in 'LR'}
    if action==qc['ACTION']:
        left=contact['L']
        need(left['66']['shared']>0 and left['66']['median_xy_mm']<1 and
             11<left['70']['min_z_mm']<13 and left['70']['shared']==0
             and contact['R']['70']['min_z_mm']<1,'QC support')
        status='F66 corrected, F70 pickup. Review R92 and turns.'
    else:
        need(action==qc['NORMALIZED'],'contact profile')
        status='HOLD: measured only. No preset support phases assumed.'
        summary={}
        for side,rows in contact.items():
            usable=[(r['median_xy_mm'],int(f)) for f,r in rows.items() if r['shared']]
            summary[side]=dict(shared_steps=len(usable),peak_mm_frame=max(usable) if usable else None)
        metrics.update(support_observations=summary)
    metrics.update(contact=contact,contact_status=status,
                   visual_quality='HOLD: inspect support, hands, hair and clothing',
                   cue_check=timing,secondary='disabled',motion_sha256=channel_digest(s,action))
    return metrics


def channel_digest(s,action=qc['ACTION']):
    rows={name:[k.co.y for k in c.keyframe_points] for name,c in qc['curves'](s,action).items()}
    return hashlib.sha256(json.dumps(rows,separators=(',',':'),sort_keys=True).encode()).hexdigest()
