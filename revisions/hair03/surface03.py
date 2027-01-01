"""Directional surface layer. U is transverse, V runs with the lock."""


def detail(graph, uv, normal, roughness, cfg):
    separate = graph.node('SeparateXYZ', 'Atlas', Vector=uv)
    # Warp a 1-D field slowly along the strand, never sample 3-D noise.
    drift = graph.scalar('SINE', graph.scalar('MULTIPLY', separate['Y'], 45))
    across = graph.scalar('MULTIPLY', separate['X'], cfg['frequency'])
    coordinate = graph.scalar('ADD', across, graph.scalar('MULTIPLY', drift, .16))
    noise = graph.node('TexNoise', 'Striations', {'noise_dimensions': '1D'},
                       W=coordinate, Scale=1, Detail=1)['Fac']
    bump = graph.node('Bump', 'Fibre relief', Strength=cfg['strength'],
                      Distance=cfg['distance'], Height=noise, Normal=normal)
    offset = graph.scalar('MULTIPLY', graph.scalar('SUBTRACT', noise, .5),
                          cfg['roughness_delta'])
    return bump['Normal'], graph.scalar('ADD', roughness, offset)
