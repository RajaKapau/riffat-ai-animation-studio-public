"""Aggregate only scalar evidence for publication. Keep coordinates and scenes private."""
import sys
from pathlib import Path
import json
import statistics


def read(path):
    return json.loads(path.read_text())


def summarize(root,k):
    check=read(root/(k+'-check.json'))
    projections=read(root/(k+'-views.json'))
    views=projections['views']
    def avg(rows):
        errors=[r['contour_px'] for r in rows if r['contour_px'] is not None]
        return dict(n=len(rows),iou=statistics.mean(r['iou'] for r in rows),
                    contour_px=statistics.mean(errors) if errors else None) if rows else None
    regional=read(root/(k+'-regional.json'))
    data=dict(all_views=avg(views),reserved=avg([r for r in views if r['review']]),
              front=regional['region'],eye_proxy=regional['eyes_left_right_px'],
              area_share=[zone['area_share'] if zone else 0 for zone in regional['zones']],
              projection_cpu_s=projections['cpu'],
              contact=read(root/(k+'-contact.json')))
    for key in ['faces','vertices','coverage','counts','clump_contacts','cross_pairs',
                'pose_max_mm','pose_added_mm','cpu','rss','packed']:
        data[key]=check[key]
    if k in 'CD':
        anchors=read(root/(k+'-attachment.json'))
        data['isolated']=len(anchors['detached'])
        data['indirect']=sum(v['contact'] is False for v in check['root_checks'].values())
        data['max_guide_turn_deg']=max(g['max_step_deg'] for g in anchors['groups'].values())
    for mode,turn in [('still',False),('turn',True)]:
        stats=[read(p) for p in (root/k).glob('*.stats') if p.name.startswith('turn')==turn]
        if stats:
            data[mode]=dict(frames=len(stats),cpu_s=sum(r['cpu'] for r in stats),
                            wall_s=sum(r['wall'] for r in stats),peak_mib=max(r['rss_mib'] for r in stats))
    return data


if __name__=='__main__':
    root=Path(sys.argv[1])
    report={k:summarize(root,k) for k in 'ABCD'}
    (root/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
