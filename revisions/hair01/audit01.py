"""Collect the synthetic measurements, with uncorrected and corrected cases separate."""
import json
from pathlib import Path
import sys


def read(file):
    return json.loads(file.read_text())


def collect(root):
    report = dict(schema='hair01/1',scope='synthetic only',blender='4.3.2',engine='Cycles CPU',
                  approval='PENDING',actual_character='NOT TESTED',native=read(root/'q/native.json'))
    for name in ['ex','bound']:
        folder = root/name
        row = read(folder/'summary.json')
        row['smoke'] = read(folder/'smoke.json')
        cli = read(folder/'output.json')
        if not cli['ok'] or cli['results']['groom']['curve_count']!=row['curves']:
            raise ValueError('inconsistent CLI/API counts')
        report[name] = row
    report['fitted'] = read(root/'fitted/smoke.json')
    return report


if __name__=='__main__':
    Path(sys.argv[2]).write_text(json.dumps(collect(Path(sys.argv[1])),indent=2,allow_nan=False)+'\n')
