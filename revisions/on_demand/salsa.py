"""Pinned internal Pixiv Salsa D proof. No general VRM/GLB importer."""
import io
import json
from pathlib import Path
import zipfile

ZIP='3ef64b3d2ffed0148e5f77f94eef938f20be09514254f7ec7ea3d3837b6aeaea'
SCENE='06a51e84ff9446354780e067d22c463c4c5356515ddb6e2d4304d6cfabe03ca4'
MANIFEST='4771beabf88c5b0b6047c8a5ee2688e66069a1297a225fca56c2350b77208cd3'
SUMS='a7d60322b2bf7bfb97c4b179cd1ca89f15919ac97bf94019b17864039f30cb9d'
DOCS=('manifest.json','meta.json','cmu.json','VRM-license.html','README.md','contact.json')


def require(ok,why):
    if not ok:
        raise ValueError(why)


def stage(data,base,gate,sha):
    require(sha(data)==ZIP,'Salsa ZIP')
    raw=Path(__file__).with_name('pixiv-rights.json').read_bytes()
    require(sha(raw)=='82a5a086bac78e255b151c2a6196b7ce6ea49929b3bacef8a78389e59e5f09b6','Pixiv approval')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        index=z.read('SHA256SUMS')
        require(sha(index)==SUMS and len(z.namelist())==25,'Salsa inventory')
        rows=[line.split('  ') for line in index.decode().splitlines()]
        require(len(rows)==24 and all(sha(z.read(n))==h for h,n in rows),'Salsa member')
        base.mkdir(mode=0o700)
        for n in DOCS+('Salsa.blend','pinned.glb'):
            (base/n).write_bytes(z.read(n))
    (base/'review.json').write_bytes(raw)
    report=gate['check'](base/'review.json','local')
    require(report['status']=='PASS' and len(report['assets'])==8 and all(
        len(report['blocked_by'][k])==8 for k in ('farm','repo')),'Pixiv rights')
    return report


def audit(s, packaged, stage=None, action=None):
    import bpy
    import numpy as np
    import hashlib
    d=bpy.data
    raw=Path('manifest.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest()==MANIFEST,'mapping')
    m=json.loads(raw)
    require(m['secondary']=='disabled' and m['up']=='Z' and m['forward']=='-Y'
            and m['blender']=='4.3.2','profile')
    rig=s.objects[m['rig']]
    bones=rig.pose.bones
    meshes=[s.objects[k] for k in m['meshes']]
    cam=s.camera
    require(len(d.scenes)==len(s.view_layers)==1 and len(d.objects)==len(s.objects)=={None:5,"T02":6,"T03":17}[stage]
            and len(bones)==154 and all(k in bones for k in m['humanoid'].values())
            and rig.animation_data.action.name==(action or m['action']) and cam.name==m['camera']
            and cam.data.type=='ORTHO' and not any(p.constraints for p in bones),'Salsa rig')
    r=s.render
    require((s.frame_start,s.frame_end,s.frame_step,r.fps,r.fps_base,r.engine,s.cycles.device)==
            (1,120,1,30,1,'CYCLES','CPU') and not r.use_border and s.use_nodes==(stage=="T03")
            and not any((d.texts,d.libraries,d.volumes,d.cache_files,d.movieclips,d.node_groups,
                         d.pointclouds,s.rigidbody_world)),'Salsa dependencies')
    paths={'//music.wav'} if packaged else set()
    require(set(bpy.utils.blend_paths())==paths and set(bpy.utils.blend_paths(packed=True))<=paths,
            'Salsa paths')
    if packaged:
        require((r.resolution_x,r.resolution_y,r.resolution_percentage,r.filepath)==
                (216,384,100,'//frames/') and not r.use_sequencer,'Salsa settings')
    else:
        require(not d.sounds and not s.sequence_editor.sequences_all,'Salsa source VSE')
    for block in d.user_map():
        a=getattr(block,'animation_data',None)
        require(not a or not (a.drivers or a.nla_tracks),'Salsa drivers')
    for o in s.objects:
        require(not (o.rigid_body or o.constraints or o.particle_systems or o.soft_body)
                and o.instance_type=='NONE' and len(o.modifiers)==int(o in meshes),'Salsa physics')
    for o,count in zip(meshes,[7977,12868,4106],strict=True):
        mod,=o.modifiers
        require(mod.type=='ARMATURE' and mod.object==rig and mod.show_render and mod.show_viewport
                and len(o.data.vertices)==count and not o.hide_render and o.visible_get()
                and o.visible_camera and o.data.materials and all(
                    p.material_index<len(o.data.materials) for p in o.data.polygons),'Salsa mesh')
        for v in o.data.vertices:
            require(abs(sum(g.weight for g in v.groups)-1)<.001 and all(
                0<=g.weight<=1 and o.vertex_groups[g.group].name in bones for g in v.groups),
                'Salsa weights')
    used=set()
    for mat in d.materials:
        require(mat.use_nodes and any(n.type=='OUTPUT_MATERIAL' and n.is_active_output
                and n.inputs['Surface'].is_linked for n in mat.node_tree.nodes),'Salsa material')
        for n in mat.node_tree.nodes:
            require(n.type not in {'SCRIPT','GROUP'},'Salsa node')
            if n.type=='TEX_IMAGE':
                require(n.image and n.image.packed_file and min(n.image.size)>0,'Salsa texture')
                used.add(n.image.name)
    require(len(used)==len(d.images)==13,'Salsa textures')
    textures={i.name:hashlib.sha256(i.packed_file.data).hexdigest() for i in d.images}
    key,=d.shape_keys
    require(key==s.objects['Face'].data.shape_keys and key.key_blocks.keys()==m['expressions']
            and len(key.key_blocks)==58 and key.animation_data.action.name=='FaceAction','expression')
    return textures


def measure(s, contact=None):
    import bpy
    import numpy as np
    rig=s.objects['Riffat.Pixiv']
    hair=[p for p in rig.pose.bones if p.name.startswith('J_Sec_Hair')]
    require(len(hair)==59,'hair')
    s.frame_set(1)
    rest=np.array([np.array(p.matrix_basis) for p in hair])
    keys=s.objects['Face'].data.shape_keys.key_blocks
    margins=[]
    low=1
    delta=0
    for f in range(1,121):
        s.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        arrays=[]
        for name in ('Body','Hair','Face'):
            o=s.objects[name].evaluated_get(dg)
            a=np.empty((len(o.data.vertices),3),dtype=np.float32)
            o.data.vertices.foreach_get('co',a.ravel())
            arrays.append(a@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world.translation))
        if contact is not None:
            contact(f, arrays[0])
        points=np.vstack(arrays)
        require(points.shape==(24951,3) and np.isfinite(points).all(),'Salsa geometry')
        cam=s.camera.evaluated_get(dg)
        matrix=cam.calc_matrix_camera(dg,x=216,y=384)@cam.matrix_world.inverted()
        clip=np.column_stack((points,np.ones(len(points))))@np.array(matrix).T
        margin=float(.5-.5*np.max(abs(clip[:,:2])))
        require(margin>=.05 and np.max(abs(clip[:,2]))<1 and points[:,2].min()>=-1e-5,
                'Salsa framing')
        margins.append(margin)
        low=min(low,float(points[:,2].min()))
        if f==1:
            first=points
        delta=max(delta,float(np.linalg.norm(points-first,axis=1).max()))
        require(np.allclose([np.array(p.matrix_basis) for p in hair],rest,atol=1e-7)
                and all(np.isfinite(k.value) and 0<=k.value<=1 for k in keys),'Salsa hair/keys')
        if f in (1,33,93,120):
            require(keys['Face_Blendshape.Fcl_EYE_Close'].value==int(f in (33,93))
                    and abs(keys['Face_Blendshape.Fcl_ALL_Fun'].value-.26)<1e-5,'blink')
    require(.01<delta<4,'Salsa motion')
    return dict(frames=120,vertices=24951,bones=154,min_margin=min(margins),
                worst_frame=margins.index(min(margins))+1,min_ground=low,displacement=delta,
                expressions=57,blink_frames=[33,93],physics='disabled: no springs or collision simulation',
                hair_static_local=59,contact='HOLD: source foot drift 67.29 mm left frame 70',
                visual_quality='HOLD: inspect turns, hands, hair and clothing')
