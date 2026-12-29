#!/usr/bin/env bash
set -euo pipefail
export MAGICK_THREAD_LIMIT=2
font=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
bg='#11131f'
mkdir -p review/{History,Controls,Lights,QC} individual
declare -A title=(
 [R4]='R4   /   Original' [R51]='R5.1   /   Native B' [Base]='B.3   /   Level 7' [C]='C   /   Shader + L02' [D]='D   /   L02 + AgX'
 [A]='A   /   Lampu' [B]='B   /   Shader'
 [L01]='L01   /   Studio' [L03]='L03   /   Pop' [L04]='L04   /   Ambient'
 [QMoon]='AgX   /   High' [QQuartz]='AgX   /   Medium High' [QCrystal]='Standard' [QVivid]='Filmic')
board() {
 local group=$1 view=$2 output=$3 w=$4
 shift 4
 local items=()
 for k in "$@"; do items+=(-label "${title[$k]}" "soft/$group/$k/$view.png");done
 magick montage -font "$font" -background "$bg" -fill '#eceafa' -pointsize 18 "${items[@]}" -tile "$#x1" -geometry "${w}x+4+10" -sampling-factor 4:4:4 -quality 94 "$output"
}
for shot in Face Hair Iris Front Quarter Side Rear Medium Full Portrait F015 F094 F210 F325 F453;do
 board renders "$shot" "review/History/$shot.jpg" 428 R4 R51 Base C D
done
for shot in Portrait F015 Medium F094;do
 board renders "$shot" "review/Controls/$shot.jpg" 426 Base A B C D
 board renders "$shot" "review/Lights/$shot.jpg" 435 L01 D L03 L04
done
for shot in Portrait F015 Medium;do
 board tests "$shot" "review/Controls/Color-$shot.jpg" 380 QCrystal QVivid QQuartz QMoon
done
for mode in History Lights Controls; do
 magick "review/$mode/Portrait.jpg" "review/$mode/Medium.jpg" -background "$bg" -append -quality 95 "review/$mode.jpg"
done
magick review/History/{Face,Iris,Hair}.jpg -background "$bg" -append -quality 95 review/Detail.jpg
for seq in '67 68 69 70 71 72 73' '199 200 201 330 331 332' '93 94 95 455 456 457'; do
 items=()
 for f in $seq;do id=$(printf 'F%03d' "$f");items+=(-label "$id" "soft/motion/D/$id.png");done
 magick montage -font "$font" -background "$bg" -fill '#eceafa' -pointsize 15 "${items[@]}" -tile 7x1 -geometry '+3+6' -quality 94 "review/QC/Frames-${seq%% *}.jpg"
done
items=()
for f in $(seq 1 24 575);do id=$(printf 'F%03d' "$f");items+=(-label "$id" "soft/motion/D/$id.png");done
magick montage -font "$font" -background "$bg" -fill '#eceafa' -pointsize 15 "${items[@]}" -tile 6x4 -geometry '+3+6' -quality 92 review/QC/Timeline.jpg
for folder in soft/renders/*; do
 tag=$(basename "$folder")
 mkdir -p "individual/$tag"
 for file in "$folder"/*.png;do
   name=$(basename "$file" .png)
   if [[ $name == Eyes ]];then continue;fi
   magick "$file" -sampling-factor 4:4:4 -quality 95 "individual/$tag/$name.jpg"
 done
done
mkdir -p individual/PNG review/Before-After
cp soft/renders/Hero/*.png individual/PNG/
title[Matched]='R5.1B.3   /   Level 7'
title[Hero]='R5.1C   /   D   /   L02'
for shot in Face F015 F094 F210; do
 width=756
 if [[ $shot == Face ]]; then width=1080; fi
 board renders "$shot" "review/Before-After/$shot.jpg" "$width" Matched Hero
done
magick montage soft/renders/Hero/{F015,F094,F210}.png -tile 3x1 -geometry '540x+4+4' -background "$bg" -sampling-factor 4:4:4 -quality 95 review/Bentham.jpg
for seq in '25 26 27 28 75 76 77 78' '1 58 61 101 210 325 351 575'; do
 items=()
 for f in $seq;do id=$(printf 'F%03d' "$f");items+=(-label "$id" "soft/motion/D/$id.png");done
 magick montage -font "$font" -background "$bg" -fill '#eceafa' -pointsize 16 "${items[@]}" -tile 4x2 -geometry '+3+5' -quality 95 "review/QC/Frames-${seq%% *}.jpg"
done
