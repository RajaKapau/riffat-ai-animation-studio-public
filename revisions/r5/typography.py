"""Private build step only. Use the official variable font and retain its OFL."""
from pathlib import Path
import json
from package5 import digest


def bold(variable, license_file, destination):
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    cfg = json.loads(Path(__file__).with_name('registry.json').read_text())['font']
    if digest(variable)!=cfg['sha256'] or digest(license_file)!=cfg['license_sha256']:
        raise ValueError('Review new source and license before using a different font revision')
    font = TTFont(variable)
    instantiateVariableFont(font,{'wght':cfg['weight']},inplace=True,updateFontNames=True)
    if font['OS/2'].usWeightClass!=700 or 'fvar' in font:
        raise ValueError('Expected static Cinzel Bold')
    font.save(destination)
