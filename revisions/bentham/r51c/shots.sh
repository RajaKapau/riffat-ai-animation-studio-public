#!/usr/bin/env bash
# Run from an empty private working directory, using paths to the three extracted sources.
set -euo pipefail
if [[ $# != 3 ]];then echo 'Usage: bash shots.sh R4 Original-R51B R51B3';exit 1;fi
d=$(cd "$(dirname "$0")" && pwd)
r4=$(realpath "$1")
native=$(realpath "$2")
base=$(realpath "$3")
test ! -e renders
mkdir evidence
# Verify historical inputs before placing different shapes in the chronology.
printf '%s  %s\n' 47cddca4ba10b7b50625bd06de162db0c038d8c87ec40c5444287bc9259f47d2 "$r4/Scene.blend" | sha256sum -c -
printf '%s  %s\n' 2ac814df9c038a1d58522eb98c8ad5141f19f30aec33c2f5b92bffa136e6b64e "$native/Scene.blend" | sha256sum -c -
run() {
 local src=$1 step=$2
 shift 2
 blender -b --factory-startup --disable-autoexec "$src/Scene.blend" -t 4 --python-exit-code 1 -P "$d/$step.py" -- "$@"
}
run "$base" build_scene package
for tag in R4 R51 Base D A B C L01 L03 L04 Hero Matched;do
 src=$base
 args=()
 case $tag in
 R4) src=$r4;;
 R51) src=$native;;
 D|Hero) src=package;;
 A) args=(native L02 Native);;
 B) args=(Pearlescent Original Native);;
 C) args=(Pearlescent L02 Native);;
 L*) args=(Pearlescent "$tag" Moon);;
 esac
 plan='448:8:Portrait,Medium,F015;480:8:F094'
 case $tag in
 R4|R51|Base|C|D) plan="$plan,F210,F325,F453;800:12:Face,Iris,Hair;544:8:Front,Quarter,Side,Rear,Full";;
 Matched) plan='756:14:F015,F094,F210;1080:24:Face';;
 Hero) plan='1080:24:Face;1024:22:Iris,Hair;864:16:Portrait,Medium;756:14:F015,F094,F210;768:14:Quarter,Full';;
 esac
 run "$src" render renders "$tag" "$plan" "${args[@]}"
done
frames=$(python3 -c "print(','.join(f'F{f:03d}' for f in sorted(set([1,58,61,67,68,69,70,71,72,73,199,200,201,210,325,330,331,332,351,453,455,456,457,575]+list(range(8,29))+list(range(75,111))+list(range(1,576,24))))))")
run package render motion D "252:4:$frames"
run "$base" render motion Base "252:4:$(printf 'F%03d\n' {75..110}|paste -sd,)"
for grade in Moon Quartz Crystal Vivid;do
 run "$base" render tests "Q$grade" '388:7:Portrait,F015,Medium' Quartz L02 "$grade"
done
run "$base" render bench Base '360:8:F015,F094,F325'
run package render bench D '360:8:F015,F094,F325'
{ echo 'tag,view,width,height,samples,wall_seconds'; cat bench/{Base,D}/timing.csv; } > evidence/benchmark.csv
bash "$d/soften.sh" renders/*/*.png motion/*/*.png tests/*/*.png
bash "$d/movies.sh"
python3 "$d/analyze.py" .
bash "$d/sheets.sh"
cp -r individual/{Hero,Matched} review/
cp "$d"/*.md review/
cp "$d/review.html" review/index.html
