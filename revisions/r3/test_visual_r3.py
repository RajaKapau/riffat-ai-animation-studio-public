"""Verify R3 protects source controls and maintains distinct material responses."""
import unittest
from types import SimpleNamespace as Obj

from visual_final import _controls, load_profile


class FinalStudio(unittest.TestCase):
    def test_native_inputs(self):
        profile = load_profile()
        self.assertEqual(profile['base'], 'sp_native_studio/v1:C')
        surface = profile['surface']
        self.assertEqual(set(surface), {'face', 'skin', 'pupil', 'cornea', 'hair',
                                        'fabric', 'silk', 'metal'})
        for settings in surface.values():
            self.assertFalse(set(settings) & {'Opacity', 'Clip', 'Base Color', 'Mode',
                                              'SDF', 'Rig Light Dir', 'Use Rig Light'})
        self.assertLess(surface['fabric']['Satin'], surface['silk']['Satin'])
        self.assertLess(surface['fabric']['Metal Reflection'], surface['metal']['Metal Reflection'])
        self.assertLess(surface['cornea']['Light Roughness'], surface['pupil']['Light Roughness'])

    def test_shared_linked_and_driven_inputs_rejected(self):
        socket = Obj(is_linked=False, path_from_id=lambda key: 'input.'+key)
        group = Obj(type='GROUP', inputs={'Fill': socket})
        tree = Obj(nodes=[group], animation_data=None)
        material = Obj(node_tree=tree, users=1)
        subject = Obj(material_slots=[Obj(link='OBJECT', material=material)])

        def edits():
            return list(_controls(subject, ['skin'], {'skin': {'Fill': .7}}))

        self.assertEqual(edits(), [(socket, .7)])
        material.users = 2
        with self.assertRaises(ValueError):
            edits()
        material.users = 1
        socket.is_linked = True
        with self.assertRaises(ValueError):
            edits()
        socket.is_linked = False
        tree.animation_data = Obj(drivers=[Obj(data_path='input.default_value')])
        with self.assertRaises(ValueError):
            edits()

    def test_light_balance(self):
        profile = load_profile()
        self.assertLessEqual(profile['saturation'], 1.03)
        lights = profile['lights']
        self.assertLess(max(lights['Key']['color']) - min(lights['Key']['color']), .06)
        for role in ('Fill', 'Rim'):
            disk = lights[role]
            self.assertLess(disk['energy_factor'] / disk['diameter_factor']**2, 1.)
