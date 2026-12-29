#!/usr/bin/env bash
# Run from the private review workspace. Input directory holds REF-01 screenshots.
set -euo pipefail
export XDG_CACHE_HOME=$(mktemp -d)
mkdir -p review/individual
font=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
names=(Depan Tiga-perempat Profil Netral Close-up-F015 Tangan-atas-F095 Detail-profil Detail-45)
sizes=(650 650 650 755 925 925 598 598)
tags=("A    /    Original     0.00" "B    /    Ringan     0.33" "C    /    Sedang     0.65" "D    /    Kuat     1.00")
board=(magick montage -font "$font" -fill '#ede5ff' -background '#171621' -pointsize 19)
refs=(180255 180015 180158)
pairs=()
for i in 0 1 2 3 4 5 6 7;do
  row=()
  k=0
  for variant in A B C D;do
    f=stills/$i-$variant.png
    row+=(-label "${tags[$k]}" "$f")
    magick "$f" -sampling-factor 4:4:4 -quality 97 "review/individual/$i-${names[$i]}-$variant.jpg"
    k=$((k+1))
  done
  "${board[@]}" "${row[@]}" -geometry 520x${sizes[$i]}+4+12 -tile 4x1 -quality 95 "review/$i-${names[$i]}.jpg"
  if ((i<3));then
    pairs+=(-label "REF-01    /    ${refs[$i]}" "$1/Screenshot 2026-12-24 ${refs[$i]}.png" -label "A     /     ${names[$i]}" stills/$i-A.png -label "C     /     ${names[$i]}" stills/$i-C.png)
  fi
done
"${board[@]}" "${pairs[@]}" -geometry 610x680+4+9 -tile 3x3 -quality 95 review/REF-01.jpg
"${board[@]}" -label "A     /     F061" stills/8-A.png -label "C     /     F061" stills/8-C.png -label "A     /     F325" stills/9-A.png -label "C     /     F325" stills/9-C.png -geometry 480x854+4+10 -tile 4x1 -quality 95 review/QC.jpg
