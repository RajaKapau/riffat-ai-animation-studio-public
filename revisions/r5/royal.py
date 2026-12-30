"""Orthographic palace kit. Units are design pixels at 1080 x 1920.
Local +Z points away from camera. All relief, rails and rings are meshes.
"""
from math import pi, sin, cos, hypot
import random
import numpy as np
import bpy
from mathutils import Matrix

TAU = 2*pi


def linear(rgb):
    return tuple(((int(rgb[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (0,2,4))


def surface(name, hexcolor, metal=0., light=1., rough=.34, glass=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*linear(hexcolor), 1)
    tree = mat.node_tree
    bs = tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = mat.diffuse_color
    bs.inputs['Metallic'].default_value = metal
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Specular IOR Level'].default_value = .26 if metal else .11
    bs.inputs['Emission Color'].default_value = mat.diffuse_color
    bs.inputs['Emission Strength'].default_value = light
    if glass:
        bs.inputs['Coat Weight'].default_value = .25
    # Distance haze across the glass and shadow falloff along the ribs.
    # Window coordinates are stable for the locked production camera.
    role = name.split(' | ')[-1]
    if role in ('blue','silk','haze','azure','night','bronze','pale','gold','moon'):
        tex = tree.nodes.new('ShaderNodeTexCoord')
        tex.location = (-1100,420)
        dist = tree.nodes.new('ShaderNodeVectorMath')
        dist.operation = 'DISTANCE'
        dist.inputs[1].default_value = (.55,.584,0.)
        dist.location = (-900,420)
        tree.links.new(tex.outputs['Window'],dist.inputs[0])
        fade = tree.nodes.new('ShaderNodeValToRGB')
        fade.location = (-690,420)
        tree.links.new(dist.outputs['Value'],fade.inputs[0])
        ramp = fade.color_ramp
        ramp.elements[1].position = .72
        ramp.interpolation = 'EASE'
        if role=='haze':
            ramp.elements[0].color = (*linear('849BC0'),1)
            ramp.elements[1].color = (*linear('101E36'),1)
            ramp.elements.new(.31).color = (*linear('395480'),1)
            ramp.elements.new(.48).color = (*linear('1A3156'),1)
        else:
            base = np.array(linear(hexcolor))
            ramp.elements[0].color = (*base,1.)
            ramp.elements[1].color = (*(base*.24),1.)
        tree.links.new(fade.outputs['Color'],bs.inputs['Emission Color'])
        tree.links.new(fade.outputs['Color'],bs.inputs['Base Color'])
        bs.inputs['Emission Strength'].default_value = light*.69
        bs.inputs['Specular IOR Level'].default_value = .08
        bs.inputs['Roughness'].default_value = .52
    mat.cycles.emission_sampling = 'NONE'
    return mat


def theatre(scene):
    frame = bpy.data.objects.new('Royal | proscenium', None)
    scene.collection.objects.link(frame)
    unit = scene.camera.data.ortho_scale / 1920.
    frame.matrix_world = (scene.camera.matrix_world @ Matrix.Translation(
        (-540*unit,960*unit,-5)) @ Matrix.Diagonal((unit,-unit,-unit,1.)))
    # Keep decorative reflections local. The approved rig retains its own world.
    colors = {
        'night':('101E36',0,.84), 'azure':('253F69',0,.88),
        'silk':('435C87',0,.79), 'haze':('6A88AE',0,.76),
        'moon':('9BB5DB',0,1.1), 'blue':('314F79',.3,.63),
        'bronze':('775029',.65,.58), 'gold':('C6A35D',.68,.84),
        'pale':('F2D89C',.5,1.04), 'rose':('E8C2BD',.2,1.7),
        'spark':('FFE1A6',.1,3.8), 'comet':('FFF3D3',0,6.4),
        'foil':('EAB651',.89,.64), 'glint':('A8D7FF',.1,2.6),
        'ivory':('F1E9DA',.04,.71,.34,True), 'rim':('DA9D40',.8,.49,.24),
        'outline':('492917',.3,.28)}
    return frame, {k:surface('Royal | '+k,*v) for k,v in colors.items()}


def place(frame, mesh, name, xyz, decor=True):
    ob = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = frame
    ob.location = xyz
    if decor:
        for ray in ('shadow','diffuse','glossy','transmission','volume_scatter'):
            setattr(ob,'visible_'+ray,False)
    return ob


class Model:
    def __init__(self):
        self.v, self.faces, self.tags = [], [], []

    def face(self, points, color):
        self.faces.append(tuple(range(len(self.v),len(self.v)+len(points))))
        self.v.extend(points)
        self.tags.append(color)

    def panel(self,x,y,z,w,h,color):
        self.face([(x+i*w/2,y+j*h/2,z) for i,j in
                   ((-1,-1),(-1,1),(1,1),(1,-1))],color)

    def tube(self,points,r,color,n=6):
        # Planar cross section transported along the projected tangent.
        for i,(x,y,z) in enumerate(points):
            a,b = points[max(0,i-1)],points[min(len(points)-1,i+1)]
            dx,dy = b[0]-a[0],b[1]-a[1]
            d = max(1e-6,hypot(dx,dy))
            start = len(self.v)
            for j in range(n):
                t = TAU*j/n
                self.v.append((x+r*dy*cos(t)/d,y-r*dx*cos(t)/d,z+r*sin(t)))
                if i:
                    u,v = start+j,start+(j+1)%n
                    self.faces.append((u-n,u,v,v-n))
                    self.tags.append(color)

    def arc(self,x,y,z,r,w,c,start=0,end=TAU,ry=None):
        count = max(16,int((end-start)*r/7))
        self.tube([(x+r*cos(t),y+(ry or r)*sin(t),z)
                   for t in np.linspace(start,end,count+1)],w,c,8)

    def disc(self,x,y,z,r,c):
        self.face([(x+r*cos(a),y-r*sin(a),z) for a in np.arange(96)*TAU/96],c)

    def star(self,x,y,z,r,c,n=4,offset=0,slim=.28):
        for j in range(2*n):
            def point(i):
                a = i*pi/n+offset
                d = r*(slim if i%2 else 1)
                return x+d*cos(a), y+d*sin(a), z
            self.face([(x,y,z-r*.26),point(j+1),point(j)],c)

    def lathe(self,x,z,profile):
        for (y,r,c),(h,s,_) in zip(profile,profile[1:]):
            for i in range(48):
                def p(j,v,a):
                    theta = j*TAU/48
                    return x+a*cos(theta),v,z+a*sin(theta)
                self.face([p(i,y,r),p(i,h,s),p(i+1,h,s),p(i+1,y,r)],c)

    def build(self,kit,name,loc=(0,0,0)):
        parent,mats = kit
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.faces)
        keys = list(dict.fromkeys(self.tags))
        for k in keys:
            mesh.materials.append(mats[k])
        mesh.polygons.foreach_set('material_index',np.array([keys.index(t) for t in self.tags],'i'))
        mesh.update()
        return place(parent,mesh,name,loc)


def palace(kit):
    rng = random.Random(67)
    hall = Model()
    hall.panel(540,960,2300,1100,1940,'night')
    # Tall lancets with layered reveals, tracery and diamond panes.
    for x,w,y in [(540,760,477),(41,256,343),(1039,256,343)]:
        r = w/2
        hall.disc(x,y,2250,r,'azure')
        hall.panel(x,(2000+y)/2,2249,w,2000-y,'azure')
        for k,c in enumerate(('blue','silk','haze')):
            rw = r*(.95-k*.068)
            hall.disc(x,y,2240-4*k,rw,c)
            hall.panel(x,(y+2000)/2,2239-4*k,2*rw,2000-y,c)
        for a in np.arange(1,8)*pi/8:
            hall.tube([(x,y,2200),(x+r*cos(a),y-r*sin(a),2200)],2,'blue')
        for d,t,c in [(1,9,'night'),(.94,3,'gold'),(.87,6,'blue'),(.81,2,'moon'),(.59,4,'azure')]:
            hall.arc(x,y,2190,r*d,t,c,pi,TAU)
        for dx in [-.93,-.61,0,.61,.93]:
            hall.tube([(x+dx*r,y,2185),(x+dx*r,1940,2185)],6,'blue')
            hall.panel(x+dx*r+3,1200,2170,2,1650,'gold')
        for h in (y,y+460,y+940):
            hall.panel(x,h,2180,w,20,'azure')
            hall.panel(x,h-8,2170,w,3,'gold')
            for dx in (-.75,-.37,0,.37,.75):
                hall.star(x+dx*r,h,2160,13,'pale')
        for dx in (-.305,.305):
            hall.arc(x+dx*r,y+r*.31,2170,r*.305,4,'azure',pi,TAU)
        for i in range(46):
            hall.star(x+rng.uniform(-.89,.89)*r,rng.uniform(y,1840),2164,rng.uniform(1,4),'moon')
    # Recessed wall courses and gold-edged ribs in front of the windows.
    for radius,thick,c in [(475,63,'night'),(421,8,'gold'),(435,6,'blue'),(455,13,'silk'),
                           (476,3,'pale'),(499,6,'gold'),(525,8,'blue')]:
        hall.arc(540,489,1960+thick,radius,thick,c,pi,TAU)
    for a in np.linspace(0,pi,43):
        hall.star(540+453*cos(a),489-453*sin(a),1930,8,'gold',offset=a)
    for x in (86,994):
        profile=[(-30,52,'night'),(318,52,'blue'),(353,64,'gold'),(363,64,'bronze'),
                 (379,58,'blue'),(392,81,'gold'),(407,81,'night'),(420,65,'silk'),
                 (483,47,'gold'),(491,48,'bronze'),(500,39,'gold'),(507,42,'blue'),
                 (1488,47,'gold'),(1500,53,'night'),(1530,57,'gold'),(1540,68,'blue'),
                 (1561,65,'night'),(1575,73,'gold'),(1584,76,'azure'),(1990,76,'night')]
        hall.lathe(x,1790,profile)
        for dx in range(-36,37,12):
            z = 1790-(42**2-dx**2)**.5
            hall.tube([(x+dx,509,z),(x+dx*1.1,1488,z-5)],3.4,'silk')
        for j in (-1,1):
            hall.arc(x+31*j,438,1722,23,4,'gold')
            hall.arc(x+31*j,438,1721,12,3,'bronze')
            hall.tube([(x+j*47,517,1747),(x+j*50,1475,1742)],2,'gold')
        hall.star(x,446,1700,36,'gold',8)
        hall.star(x,446,1689,19,'pale')
    for y,h,c in [(1570,20,'gold'),(1620,79,'night'),(1660,6,'pale'),(1840,360,'azure'),
                  (1710,8,'gold'),(1880,90,'night')]:
        hall.panel(540,y,1500-y*.05,1120,h,c)
    for x in range(0,1200,72):
        hall.arc(x,1760,1390,32,3,'gold')
        hall.star(x,1760,1380,25,'silk')
    for x in (212,848):
        for dx in (-38,0,38):
            h = 667-abs(dx)*1.65
            hall.tube([(x+dx,414,1610),(x+dx,h,1610)],1.25,'gold')
            hall.arc(x+dx,h,1608,8,1.25,'pale')
            hall.star(x+dx,h+20,1600,16,'gold')
            hall.star(x+dx,h+20,1594,7,'spark')
    for x in (86,994):
        for y in (125,142,164,281,305,609,1360,1390,1410):
            hall.panel(x,y,1730,80,2,'gold')
        for y in (210,550,1300):
            for d in (-1,1):
                hall.tube([(x,y-42,1712),(x+d*15,y,1712),(x,y+42,1712)],2,'gold')
            hall.star(x,y,1708,9,'pale')
    hall.build(kit,'Hall | lancets, fluted columns and gilt archivolts')


def glyph(body,font,kit,loc,wh,name,metal=False):
    curve = bpy.data.curves.new(name,'FONT')
    curve.body = body
    curve.font = font
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.resolution_u = 10
    ob = bpy.data.objects.new('Typesetter',curve)
    bpy.context.scene.collection.objects.link(ob)
    def points():
        bpy.context.view_layer.update()
        m = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        v = np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('co',v.ravel())
        return m,v
    m,v = points()
    mid = (v.min(0)+v.max(0))/2
    scale = wh/np.ptp(v[:,:2],0)
    bpy.data.meshes.remove(m)
    result = []
    layers = [('pale',0,0,1)] if not metal else [('outline',6.1,6,2),('rim',3.3,1,2.1),('ivory',0,-3,1.15)]
    for color,expand,z,r in layers:
        curve.offset = expand/scale.mean()
        curve.extrude = 1.8/scale.mean()
        curve.bevel_depth = r/scale.mean()
        curve.bevel_resolution = 3
        m,v = points()
        v = (v-mid)*[scale[0],-scale[1],-scale.mean()]
        v[:,2] += z
        m.vertices.foreach_set('co',v.astype('f').ravel())
        m.update()
        m.materials.append(kit[1][color])
        result.append(place(kit[0],m,name+' | '+color,loc,not metal))
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.curves.remove(curve)
    return result


def clock(kit,font):
    center = (559,326,1520)
    dial = Model()
    dial.disc(0,0,45,298,'night')
    dial.disc(0,0,42,213,'azure')
    for radius,width,c in [(300,6,'bronze'),(294,3,'pale'),(282,2,'gold'),(261,1,'gold'),
                           (218,2,'gold'),(211,4,'bronze'),(206,1.5,'pale'),(168,1,'gold'),
                           (88,1,'gold'),(39,4,'gold')]:
        dial.arc(0,0,25,radius,width,c)
    for j in range(120):
        a = j*TAU/120
        def tick(d):
            return d*sin(a),-d*cos(a),14
        dial.tube([tick(279),tick(264 if j%5==0 else 272)],2 if j%5==0 else .85,'gold')
    for i,text in enumerate('XII I II III IV V VI VII VIII IX X XI'.split()):
        a = i*TAU/12
        pos = (center[0]+240*sin(a),center[1]-240*cos(a),center[2]+7)
        for ob in glyph(text,font,kit,pos,(min(69,len(text)*16+6),27),'Hour '+text):
            ob.rotation_euler.z = a
        a += pi/12
        dial.star(239*sin(a),-239*cos(a),12,6,'gold',offset=a)
    rng = random.Random(12)
    for j in range(117):
        a,r = rng.random()*TAU,rng.uniform(86,198)
        dial.star(r*cos(a),r*sin(a),30,rng.uniform(1.1,3.6),'moon' if j%4 else 'gold')
    dial.build(kit,'Clock | midnight chapter ring',center)
    for i in range(2):
        ring = Model()
        r = 196-i*35
        ring.arc(0,0,0,r,2.25,'gold',ry=r*(.64+.18*i))
        for j in range(16):
            a = j*TAU/16
            ring.star(r*cos(a),r*(.64+.18*i)*sin(a),-3,9 if j%4==0 else 4,'pale',offset=a)
        o = ring.build(kit,'Orrery | orbit '+str(i+1),(*center[:2],1490-28*i))
        for f in range(240):
            o.rotation_euler = (.16*cos(f/60+i),.09*sin(f/60+i),(-1)**i*(.56+f*.0036))
            o.keyframe_insert(data_path='rotation_euler',frame=f)
    sun = Model()
    sun.star(0,0,0,93,'gold',16,slim=.45)
    sun.disc(0,0,-28,32,'bronze')
    sun.star(0,0,-31,28,'spark',8)
    sun.build(kit,'Clock | North star',(*center[:2],1400))
    for i in range(2):
        hand = Model()
        h = [193,148][i]
        hand.tube([(0,36,0),(0,-h,0)],3.8 if i else 2.8,'pale')
        hand.star(0,-h+15,-5,21,'gold')
        o = hand.build(kit,'Clock | hand '+str(i),(*center[:2],1430+i*10))
        for f,a in [(0,-.79 if i==0 else -.09),(202,0.),(239,0.)]:
            o.rotation_euler.z = a
            o.keyframe_insert(data_path='rotation_euler',frame=f)
