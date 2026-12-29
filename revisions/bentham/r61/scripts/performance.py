"""Shared Blender policies. No dependency on a particular shot or rig."""
import json
import math
import os
from pathlib import Path
import subprocess
from collections import Counter


def thread_budget(requested, quota=Path('/sys/fs/cgroup/cpu.max')):
    available = len(os.sched_getaffinity(0))
    try:
        limit, period = quota.read_text().split()
        available = min(available, max(1, math.ceil(int(limit) / int(period))))
    except (OSError, ValueError, ZeroDivisionError):
        pass  # No cgroup v2 quota
    if not 0 <= requested <= available:
        raise ValueError(f'Choose 0 (automatic) or 1..{available} threads')
    return min(requested or available, 1024)


def select_gpu(prefs, cycles, backends):
    errors = []
    for backend in backends:
        if backend not in ('OPTIX', 'CUDA'):
            raise ValueError('Unsupported GPU backend')
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            gpu, = [d for d in prefs.get_devices_for_type(backend) if d.type == backend]
            for d in prefs.devices:
                d.use = d.id == gpu.id and d.type == backend
            cycles.device = 'GPU'
            if (cycles.device != 'GPU' or not gpu.use or not prefs.has_active_device()
                    or sum(d.use for d in prefs.devices) != 1):
                raise ValueError('GPU selection inactive or ambiguous')
            return backend, gpu.name
        except (TypeError, ValueError, RuntimeError) as exc:
            errors.append(f'{backend} {exc}')
    raise RuntimeError('Single active GPU required. ' + ' / '.join(errors))


def pin_backend(folder, key, backend):
    """Called under the controller lock before writing any sequence frame."""
    path = folder / 'backend.json'
    expected = dict(key=key, backend=backend)
    if path.exists():
        if json.loads(path.read_text()) != expected:
            raise RuntimeError('Sequence changed. Restore backend/package or use fresh output.')
    else:
        if any(folder.glob('*.sha256')):
            raise RuntimeError('Unknown sequence backend. Use fresh output.')
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(expected))
        tmp.replace(path)


def inventory(scene, data):
    mods = [m for o in scene.objects for m in o.modifiers if m.show_render]
    systems = [p for o in scene.objects for p in o.particle_systems if p.use_hair_dynamics]
    caches = [getattr(m, 'point_cache', None) for m in mods] + [p.point_cache for p in systems]
    return dict(objects=Counter(o.type for o in scene.objects),
                modifiers=Counter(m.type for m in mods),
                base_vertices=sum(len(m.vertices) for m in data.meshes),
                shape_keys=sum(len(k.key_blocks) for k in data.shape_keys),
                curves=sum(len(a.fcurves) for a in data.actions),
                dynamic_hair=len(systems),
                caches=Counter('baked' if c.is_baked else 'live' for c in caches if c),
                images=len(data.images),
                shader_nodes=sum(len(m.node_tree.nodes) for m in data.materials if m.use_nodes),
                compositor_nodes=len(scene.node_tree.nodes) if scene.use_nodes else 0)


class Composer:
    """One ordered request per plate. Never reuse the plate before validation."""
    def __init__(self, command, reuse):
        self.command = command
        self.process = subprocess.Popen([*command, '--stream'], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, text=True) if reuse else None

    def submit(self, *args):
        args = list(map(str, args))
        if self.process is None:
            return json.loads(subprocess.check_output([*self.command, *args], text=True))
        self.process.stdin.write(json.dumps(args) + '\n')
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError('Compositor failed before receipt')
        return json.loads(line)

    def close(self):
        if self.process is not None:
            self.process.stdin.close()
            self.process.stdout.close()
            if self.process.wait():
                raise RuntimeError('Compositor exited with failure')


def milestones(lines):
    """First Blender status timestamps, never interpret overlapping phases as durations."""
    import re
    pattern = re.compile(r'Fra:(\d+) .*?\| Time:(\d+):(\d+\.\d+) \| (.*)')
    phases = {'Syncing': 'sync', 'Updating Mesh': 'mesh', 'BVH': 'bvh',
              'Updating Shader': 'shader', 'Loading render kernels': 'kernel',
              'Updating Device': 'device', 'Sample ': 'sampling', 'Denoising': 'denoise',
              'Compositing': 'compositor', 'Finished': 'finished'}
    result = {}
    row = None
    for line in lines:
        match = pattern.match(line)
        if match:
            frame, minutes, seconds, status = match.groups()
            row = result.setdefault(int(frame), {})
            for token, name in phases.items():
                if '| ' + token in '| ' + status or (name == 'bvh' and token in status):
                    row.setdefault(name, int(minutes) * 60 + float(seconds))
        elif row is not None and (save := re.search(r'\(Saving: (\d+):(\d+\.\d+)\)', line)):
            row['save_duration'] = int(save[1]) * 60 + float(save[2])
    return result
