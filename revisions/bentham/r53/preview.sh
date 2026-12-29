#!/usr/bin/env bash
# Run inside the private replay directory. R5.1C render.py creates temporary diagnostic cameras only.
set -euo pipefail
: "${OIDN:?Set OIDN to an absolute path to oidnDenoise 2.5.1}"
d=$(cd "$(dirname "$0")" && pwd)
c="$d/../r51c"
cfg="$d/profiles/bentham.json"
ids=$(seq -s , 58 110),$(seq -s , 205 229)
for tag in A D;do
    python3 "$d/diagnostic.py" "$tag" package front,side,rear "$ids"
done
python3 "$d/diagnostic.py" D package front,rear "$ids" "$cfg" A
for tag in A B C D; do
    frames=$(printf 'F%03d\n' {67..96}|paste -sd,)
    if [[ $tag == D || $tag == A ]];then frames=$(printf 'F%03d\n' {60..110} {211..237}|paste -sd,);fi
    function render_review() {
        local folder=$1 settings=$2
        blender -b --factory-startup --disable-autoexec package/Scene.blend -t 4 --python-exit-code 1 \
            --python-expr "import bpy;bpy.data.objects['Bentham_arm'].animation_data.action=bpy.data.actions['R5.3 • $tag'];bpy.context.scene.frame_set(1)" \
            -P "$c/render.py" -- "$folder" "$tag" "$settings"
        bash "$c/soften.sh" "$folder/$tag"/*.png
    }
    render_review production "252:4:$frames"
    if [[ $tag == A || $tag == D ]];then render_review detail '756:14:F094;540:8:F061,F067,F324';fi
done
python3 "$d/movies.py" Bars-D Bars-ABCD Bars-AD Front Side Rear Detail Deviation
python3 "$d/charts.py" evidence
python3 "$d/video_qc.py" Review evidence/videos.json
