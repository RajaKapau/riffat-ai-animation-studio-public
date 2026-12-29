"""Adapter for PaoloESAN Gacha Setup v3.9.6 release. No add-on registration."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from pairing import ROLES

DIGEST = 'c0cbfe268ef42daf5ae6f54b7c5318d5b61d1387e5e0c4de39c9e973dab0bab0'


def unpack(archive, destination):
    raw = Path(archive).read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError('expected audited Gacha_Setup-v3.9.6.zip release')
    with ZipFile(BytesIO(raw)) as z:
        for name in z.namelist():
            if ((name.startswith('setup_wizard/sp_shader/') and name.endswith('.py'))
                    or name == 'setup_wizard/shaders/sp/Silver Palace Shader.blend'):
                z.extract(name, destination)
    return Path(destination)/'setup_wizard/sp_shader/__init__.py'


def bind(scene, character, jobs, archive):
    import bpy
    with TemporaryDirectory() as tmp:
        spec = spec_from_file_location('_riffat_sp396', unpack(archive, tmp))
        sp = module_from_spec(spec)
        if spec.name in sys.modules:
            raise RuntimeError('start a fresh process for each scene')
        sys.modules[spec.name] = sp
        spec.loader.exec_module(sp)
        from _riffat_sp396 import control, matbuild, session
        obj = bpy.data.objects.new('SP_Control', None)
        scene.collection.objects.link(obj)
        control.initialize(obj, character)
        with session.building(obj):
            sp.build_groups()
            for mat, role, name, mi in jobs:
                mat['_sp_control'] = obj
                kind = ROLES[role]
                if kind in matbuild.EYE_MODE:
                    matbuild.build_eye(mat, name, mi, kind)
                else:
                    getattr(matbuild, 'build_'+kind)(mat, name, mi)
                control.wire_materials([(mat, kind)])
