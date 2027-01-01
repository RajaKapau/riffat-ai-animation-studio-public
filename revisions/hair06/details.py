"""Additional detail modules for an audited V-longitudinal atlas and symmetric brows."""


def fibers(g,c,a,uv,color,n,rough,p):
    f = p['fiber']
    u,v,_ = g.node('SeparateXYZ','Atlas axes',Vector=uv)
    z = g.node('CameraData','Distance')['View Distance']
    fade = g.sub(1,g.ramp(z,f['near'],f['far']))
    root = a['root_tip']
    flow = g.node('SeparateXYZ','Flow drift',Vector=a['strand_direction'])
    drift = g.add(g.mul(.002,root),g.mul(.0008,flow[0]))
    axis = g.add(u,g.add(g.mul(.0012,v),drift))

    def band(freq):
        out = g.node('TexNoise','Longitudinal variation',{'noise_dimensions':'1D'},
                     W=axis,Scale=freq,Detail=1.0,Roughness=.42)['Fac']
        return g.sub(out,.5)

    broad = g.mul(.74,band(f['frequency']*.31))
    fine = g.mul(fade,band(f['frequency']))
    amp = g.mul(c['Fiber'],g.add(.28,g.mul(.72,fade)))
    d = g.mul(amp,g.add(broad,fine))
    bump = g.node('Bump','Fiber relief',Normal=n,Height=d,
                  Distance=f['distance'],Strength=.36)['Normal']
    return g.vec('SCALE',color,g.add(1,g.mul(.51,d))), bump, g.add(rough,g.mul(.115,d))


def visibility(g,c,a,geo,p,surf,clear):
    """Intersect the view ray with the fitted brow depth, in bind object space."""
    def local(k,kind):
        v = g.node('VectorTransform','Local '+k,{'vector_type':kind,'convert_from':'WORLD',
                   'convert_to':'OBJECT'},Vector=geo[k])[0]
        return g.node('SeparateXYZ',k,Vector=v)

    def poly(coeffs,u):
        result = coeffs[0]
        for coeff in coeffs[1:]:
            result = g.add(g.mul(u,result),coeff)
        return result

    x,y,z = local('Position','POINT')
    ix,iy,iz = local('Incoming','VECTOR')
    front = g.sub(0,iy)
    denom = g.scalar('MAXIMUM',front,.35)
    bx = x
    for _ in range(4):
        t = g.scalar('DIVIDE',g.sub(g.scalar('ABSOLUTE',bx),p['start']),p['span'])
        u = g.scalar('MINIMUM',1,g.scalar('MAXIMUM',0,t))
        depth = g.scalar('DIVIDE',g.sub(poly(p['y'],u),y),denom)
        bx = g.sub(x,g.mul(depth,ix))
    delta = g.scalar('ABSOLUTE',g.sub(g.sub(z,g.mul(depth,iz)),poly(p['z'],u)))
    radius = g.mul(p['width'],g.sub(1,g.mul(.53,g.mul(u,u))))
    band = g.sub(1,g.ramp(delta,g.mul(.28,radius),g.mul(1.34,radius)))
    weight = g.node('LightPath','Only camera')['Is Camera Ray']
    for gate in [a['brow_overlap'],g.add(.68,g.mul(.32,a['transparency_mask'])),
                 g.ramp(front,.66,.96),g.ramp(t,-.02,.07),g.sub(1,g.ramp(t,.89,1.01)),
                 g.ramp(depth,0,.003),g.sub(1,g.ramp(depth,.8*p['depth'],p['depth'])),band]:
        weight = g.mul(weight,gate)
    pigment = g.node('BsdfDiffuse','Projected pigment',Color=p['pigment'])[0]
    layer = g.node('MixShader','Layer',inputs={0:g.mul(c['Ink'],weight),1:surf,2:pigment})[0]
    return g.node('MixShader','Window',inputs={0:g.mul(c['Window'],weight),1:layer,2:clear})[0]
