import bpy,numpy as np,bmesh,sys,json
from pathlib import Path
def scan(path):
 bpy.ops.wm.open_mainfile(filepath=path,load_ui=False,use_scripts=False)
 obj=bpy.data.objects['Kirana.Skin']; sc=bpy.context.scene
 assert sc.frame_end==120 and sc.render.fps==30
 bm=bmesh.new();bm.from_mesh(obj.data);nm=sum(not e.is_manifold for e in bm.edges);bm.free()
 out=[];minimum=1.;neg=[]
 for f in range(1,121):
  sc.frame_set(f); m=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
  x=np.array([tuple(m.matrix_world@v.co) for v in m.data.vertices]);assert np.isfinite(x).all()
  m.data.calc_loop_triangles(); tri=np.array([tuple(t.vertices) for t in m.data.loop_triangles])
  a,b,c=x[tri].transpose(1,0,2); area=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
  neg.append(int(sum(area<1e-10)));minimum=min(minimum,float(x[:,2].min()));out.append(x)
 return np.stack(out),nm,neg,minimum
a,an,az,ag=scan(sys.argv[-2]);b,bn,bz,bg=scan(sys.argv[-1])
idx=np.array([i//70*52+min(51,max(0,i%70-9)) for i in range(3500)])
diff=float(np.linalg.norm(a-b[:,idx],axis=2).max())
assert a.shape==(120,3500,3) and b.shape==(120,2600,3) and max(bz)==0 and bn==0 and diff==0
assert len({q.tobytes() for q in b})==120 and bg>=0 and bg==ag
rep=dict(frames=120,a05_near_triangle_range=[min(az),max(az)],a06_near_triangle_range=[min(bz),max(bz)],nonmanifold_edges=[an,bn],max_remapped_delta_m=diff,ground_min_m=bg)
Path('atlas-a06.json').write_text(json.dumps(rep,indent=2))
print(rep)
