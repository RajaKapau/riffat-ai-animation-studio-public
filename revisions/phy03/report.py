"""Bundle numerical evidence only. Match cached A against the previous report."""
from model import Path, sys, json, np, dump, prev, estimate, CONFIG


def timings(d,m):
    ids = m.ids[0]
    y = d[:,ids,1]
    mid = y[:,m.depth[ids]==.5].mean(axis=1)
    front = y[:,m.depth[ids]>.8].mean(axis=1)
    # Six complete cycles, cyclic shift of the sampled peak, no interpolation.
    diff = front.reshape(6,15).argmax(1)-mid.reshape(6,15).argmax(1)
    return ((diff+7)%15-7).tolist()


def report(root,prior):
    data = json.loads((root/'results.json').read_text())
    m = prev.Fixture()
    for row in data['benchmark']:
        if row['case']=='loop':
            h = row['hz']
            k = row['backend']
            path = prior/f'C-loop-{h}.npy' if k=='A' else root/f'{k}-loop-{h}.npy'
            d = np.load(path)
            if abs(estimate(d,m)['phase_lag_ms']-row['loop_2hz']['phase_lag_ms'])>1e-6:
                raise ValueError('cache mismatch')
            row['peak_shift_frames_30fps'] = timings(d,m)
    data['blender'] = {k:json.loads((root/'rig'/f'{k}.json').read_text())
                       for k in ('host','bake','reload')}
    data['material_screen'] = json.loads((root/'probe.json').read_text())
    data['config'] = CONFIG
    data['source_A'] = 'validation/phy02.json / C'
    return data


if __name__=='__main__':
    dump(sys.argv[3],report(Path(sys.argv[1]),Path(sys.argv[2])))
