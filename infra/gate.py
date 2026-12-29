"""Verify the required set against Drive. Owner access and dependency checks require explicit evidence."""
from artifacts import check, rc, ROOT, FOLDERS
import json,sys,subprocess,hashlib
from pathlib import Path

def gate(expected, status, receipt, access):
    ref='refs/heads/'+status['branch']
    actual=subprocess.check_output(['git','ls-remote','origin',ref],text=True).split()
    if actual!=[status['active_commit'],ref]:raise ValueError('Checkpoint not verified')
    if not receipt.is_file():raise ValueError('Remote manifest missing')
    raw=receipt.read_bytes()
    sha=hashlib.sha256(raw).hexdigest()
    root='riffat:'+ROOT+'/'
    check(root+FOLDERS[-1]+'/'+sha+'.json',dict(size=len(raw),sha256=sha))
    rows={x['id']:x for x in json.loads(raw)}
    if not expected:raise ValueError('Required set missing')
    for item in expected:
        x=rows[item['id']]
        for key in ('commit','size','phase','character','sha256'):
            if x[key]!=item[key]:raise ValueError(key)
        if x['backend']!='drive' or x['verification']!='verified' or x['upload']!='stored':
            raise ValueError('Missing Drive evidence')
        check(root+x['location'],x)
    evidence=json.loads(access.read_text())
    if evidence['manifest']!=sha or not all(evidence[k] for k in
        ('owner_preview_confirmation','dependency_restore_report','engineering_report')):
        raise ValueError('Owner or recovery evidence missing')
    return 'PASS'

if __name__=='__main__':
    try:
        print(gate(json.load(open('ARTIFACT_MANIFEST.json')),json.load(open('STATUS.json')),
                   Path(sys.argv[1]),Path(sys.argv[2])))
    except Exception as e:
        print('BLOCKED',type(e).__name__)
        sys.exit(1)
